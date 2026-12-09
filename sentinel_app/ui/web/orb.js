/* Orbe 3D do Sentinel — esfera wireframe com perspectiva, anéis e brilho.
   Sem bibliotecas: canvas 2D com projeção 3D de verdade.
   Para a voz (futuro): orb.nivel = 0..1 (ou chame orb.pulsar()). */
(function () {
  "use strict";

  class Orbe {
    constructor(canvas, opcoes) {
      this.cv = canvas;
      this.ctx = canvas.getContext("2d", { alpha: true, desynchronized: true });
      this.ctx.imageSmoothingEnabled = true;
      this.op = Object.assign({ raio: 0.30, pontos: 1, aneis: true }, opcoes || {});
      this.ax = -0.35;
      this.ay = 0.6;
      this.t = 0;
      this.nivel = 0;
      this.modo = "idle";
      this.ultimo = 0;
      this.rodando = false;
      this.dpr = Math.min(window.devicePixelRatio || 1, 2.5);
      this._criarEsfera();
      this._criarSprite();
      this._resize();
      window.addEventListener("resize", () => this._resize());
      // desenha o primeiro quadro já: a janela pode estar atrás de outra e o
      // navegador adia o requestAnimationFrame, deixando o canvas vazio.
      try { this._desenhar(performance.now() / 1000); } catch (e) { /* ignora */ }
      this.rodando = true;
      requestAnimationFrame((ts) => this._loop(ts));
    }

    _criarEsfera() {
      const LAT = 15, LON = 30;
      const pts = [], id = [];
      const poloN = pts.length;
      pts.push({ x: 0, y: 1, z: 0 });
      for (let i = 1; i < LAT; i++) {
        const phi = (Math.PI * i) / LAT;
        const y = Math.cos(phi);
        const r = Math.sin(phi);
        id[i] = [];
        for (let j = 0; j < LON; j++) {
          const th = (2 * Math.PI * j) / LON;
          id[i][j] = pts.length;
          pts.push({ x: r * Math.cos(th), y: y, z: r * Math.sin(th) });
        }
      }
      const poloS = pts.length;
      pts.push({ x: 0, y: -1, z: 0 });
      const arestas = [];
      for (let i = 1; i < LAT; i++) {
        for (let j = 0; j < LON; j++) {
          arestas.push([id[i][j], id[i][(j + 1) % LON]]);
          if (i + 1 < LAT) arestas.push([id[i][j], id[i + 1][j]]);
        }
      }
      for (let j = 0; j < LON; j++) {
        arestas.push([id[1][j], poloN]);
        arestas.push([id[LAT - 1][j], poloS]);
      }
      // partículas soltas ao redor
      const poeira = [];
      for (let k = 0; k < 110; k++) {
        const u = Math.random() * 2 - 1;
        const a = Math.random() * Math.PI * 2;
        const s = Math.sqrt(1 - u * u);
        poeira.push({ x: s * Math.cos(a), y: u, z: s * Math.sin(a),
                      r: 1.08 + Math.random() * 0.55, f: Math.random() * 6.28 });
      }
      this.pts = pts;
      this.arestas = arestas;
      this.poeira = poeira;
    }

    _criarSprite() {
      const s = document.createElement("canvas");
      s.width = s.height = 40;
      const c = s.getContext("2d");
      const g = c.createRadialGradient(20, 20, 0, 20, 20, 20);
      g.addColorStop(0, "rgba(235,253,255,1)");
      g.addColorStop(0.22, "rgba(120,235,255,0.95)");
      g.addColorStop(0.5, "rgba(69,226,255,0.35)");
      g.addColorStop(1, "rgba(31,123,255,0)");
      c.fillStyle = g;
      c.fillRect(0, 0, 40, 40);
      this.sprite = s;
    }

    _resize() {
      const w = window.innerWidth, h = window.innerHeight;
      this.cv.width = Math.floor(w * this.dpr);
      this.cv.height = Math.floor(h * this.dpr);
      this.cv.style.width = w + "px";
      this.cv.style.height = h + "px";
      this.w = w;
      this.h = h;
      this.cx = w * 0.5;
      this.cy = h * 0.46;
      this.R = Math.min(w, h) * this.op.raio;
    }

    _proj(x, y, z) {
      const p = 1.62;
      const s = p / (p - z * 0.92);
      return { x: this.cx + x * this.R * s, y: this.cy + y * this.R * s,
               z: z, s: s };
    }

    _rot(p, cy, sy, cx, sx) {
      const x1 = p.x * cy + p.z * sy;
      const z1 = -p.x * sy + p.z * cy;
      const y2 = p.y * cx - z1 * sx;
      const z2 = p.y * sx + z1 * cx;
      return { x: x1, y: y2, z: z2 };
    }

    _loop(ts) {
      if (!this.rodando) return;
      const alvo = 1000 / 60;
      if (!this.ultimo || ts - this.ultimo >= alvo - 1.5) {
        this.ultimo = ts;
        this._desenhar(ts / 1000);
      }
      requestAnimationFrame((t) => this._loop(t));
    }

    _desenhar(t) {
      const dt = Math.min(0.05, t - (this._tAnterior || t));
      this._tAnterior = t;
      this.t = t;
      const ctx = this.ctx;
      const W = this.cv.width, H = this.cv.height;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, W, H);
      ctx.scale(this.dpr, this.dpr);
      ctx.imageSmoothingEnabled = true;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";

      const andando = this.modo === "pensando" ? 1.7 : 1;
      this.ay += dt * 0.22 * andando;
      this.ax = -0.38 + Math.sin(t * 0.23) * 0.10;
      const respira = 1 + Math.sin(t * 0.9) * 0.016 + this.nivel * 0.05;
      const R = this.R * respira;
      const cx = this.cx, cy = this.cy;

      // halo
      const halo = ctx.createRadialGradient(cx, cy, R * 0.2, cx, cy, R * 2.1);
      halo.addColorStop(0, "rgba(24,120,255,0.20)");
      halo.addColorStop(0.42, "rgba(69,226,255,0.08)");
      halo.addColorStop(1, "rgba(4,8,15,0)");
      ctx.fillStyle = halo;
      ctx.fillRect(0, 0, this.w, this.h);

      // núcleo
      const nucleo = ctx.createRadialGradient(cx - R * 0.12, cy - R * 0.14, R * 0.05,
                                              cx, cy, R * 0.92);
      nucleo.addColorStop(0, "rgba(190,250,255,0.95)");
      nucleo.addColorStop(0.18, "rgba(69,226,255,0.55)");
      nucleo.addColorStop(0.55, "rgba(18,90,190,0.20)");
      nucleo.addColorStop(1, "rgba(4,8,15,0)");
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.fillStyle = nucleo;
      ctx.beginPath();
      ctx.arc(cx, cy, R * 0.92, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      const cyy = Math.cos(this.ay), syy = Math.sin(this.ay);
      const cxx = Math.cos(this.ax), sxx = Math.sin(this.ax);

      // anéis orbitais (atrás)
      if (this.op.aneis) {
        this._aneis(ctx, t, "back");
      }

      // poeira
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (const p of this.poeira) {
        const r = this._rot({ x: p.x * p.r * 1.18, y: p.y * p.r * 1.18,
                              z: p.z * p.r * 1.18 }, cyy, syy, cxx, sxx);
        const q = this._proj(r.x, r.y, r.z);
        const a = 0.06 + ((r.z + 1) / 2) * 0.18;
        const tam = 2.2 + ((r.z + 1) / 2) * 3.4;
        ctx.globalAlpha = a;
        ctx.drawImage(this.sprite, q.x - tam / 2, q.y - tam / 2, tam, tam);
      }
      ctx.restore();

      // arestas
      const P = new Array(this.pts.length);
      for (let i = 0; i < this.pts.length; i++) {
        const r = this._rot(this.pts[i], cyy, syy, cxx, sxx);
        P[i] = this._proj(r.x, r.y, r.z);
      }
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.lineWidth = 1.15;
      for (const [a, b] of this.arestas) {
        const pa = P[a], pb = P[b];
        const z = (pa.z + pb.z) / 2;
        if (z < -0.55) continue;
        const al = 0.035 + ((z + 1) / 2) * 0.22;
        ctx.strokeStyle = `rgba(${Math.round(60 + 120 * ((z + 1) / 2))},${Math.round(190 + 55 * ((z + 1) / 2))},255,${al})`;
        ctx.beginPath();
        ctx.moveTo(pa.x, pa.y);
        ctx.lineTo(pb.x, pb.y);
        ctx.stroke();
      }

      // pontos
      for (let i = 0; i < P.length; i++) {
        const q = P[i];
        const k = (q.z + 1) / 2;
        if (k < 0.18) continue;
        const tam = (2.0 + k * 5.0) * (0.85 + this.nivel * 0.5);
        ctx.globalAlpha = 0.10 + k * 0.75;
        ctx.drawImage(this.sprite, q.x - tam / 2, q.y - tam / 2, tam, tam);
      }
      ctx.restore();

      // anéis orbitais (frente)
      if (this.op.aneis) {
        this._aneis(ctx, t, "front");
      }

      // arco de energia
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(t * 0.55);
      ctx.strokeStyle = "rgba(120,240,255,0.55)";
      ctx.lineWidth = 2;
      ctx.setLineDash([3, 14]);
      ctx.beginPath();
      ctx.arc(0, 0, R * 1.16, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([1, 0]);
      ctx.restore();

      // pulso quando pensa
      if (this.modo === "pensando") {
        const f = (t * 0.9) % 1;
        ctx.save();
        ctx.globalAlpha = (1 - f) * 0.35;
        ctx.strokeStyle = "rgba(69,226,255,1)";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(cx, cy, R * (1.02 + f * 0.55), 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }
    }

    _aneis(ctx, t, camada) {
      const defs = [
        { r: 1.34, incl: 0.62, giro: 0.30, vel: 0.16, cor: "69,226,255" },
        { r: 1.52, incl: -0.92, giro: 0.15, vel: -0.11, cor: "80,150,255" },
        { r: 1.72, incl: 1.18, giro: 0.55, vel: 0.07, cor: "120,220,255" },
      ];
      for (const d of defs) {
        const ang = t * d.vel + d.giro;
        const pontos = [];
        for (let i = 0; i <= 180; i++) {
          const a = (i / 180) * Math.PI * 2;
          let x = Math.cos(a) * d.r, y = Math.sin(a) * d.r, z = 0;
          // inclina o anel
          const yy = y * Math.cos(d.incl) - z * Math.sin(d.incl);
          const zz = y * Math.sin(d.incl) + z * Math.cos(d.incl);
          // gira em torno de Y
          const xx = x * Math.cos(ang) + zz * Math.sin(ang);
          const z2 = -x * Math.sin(ang) + zz * Math.cos(ang);
          // mesma câmera da esfera
          const r = this._rot({ x: xx, y: yy, z: z2 },
                              Math.cos(this.ay), Math.sin(this.ay),
                              Math.cos(this.ax), Math.sin(this.ax));
          if ((camada === "front") !== (r.z >= 0)) continue;
          pontos.push(this._proj(r.x, r.y, r.z));
        }
        if (pontos.length < 2) continue;
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        ctx.strokeStyle = `rgba(${d.cor},${camada === "front" ? 0.42 : 0.18})`;
        ctx.lineWidth = camada === "front" ? 1.45 : 1.05;
        ctx.beginPath();
        ctx.moveTo(pontos[0].x, pontos[0].y);
        for (let i = 1; i < pontos.length; i++) ctx.lineTo(pontos[i].x, pontos[i].y);
        ctx.stroke();
        ctx.restore();
      }
    }
  }

  window.Orbe = Orbe;
})();
