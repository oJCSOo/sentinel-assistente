# -*- coding: utf-8 -*-
"""Interface do Sentinel 3.0: uma página local (HTML/CSS/JS) mostrada numa janela própria."""

HTML = r"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>Sentinel</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--bg:#090d13;--bg2:#0d131b;--panel:#121a25;--card:#162131;--line:#1f2d3f;--txt:#e7eef7;--mut:#8497ab;--acc:#22d3ee;--acc2:#6366f1;--warn:#fbbf24;--err:#f87171;--ok:#4ade80}
@media (prefers-color-scheme:light){:root{--bg:#f3f6fb;--bg2:#ffffff;--panel:#ffffff;--card:#f1f5fa;--line:#dde5ef;--txt:#0e1a2a;--mut:#5a6b7f;--acc:#0891b2;--acc2:#4f46e5}}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%}
body{font:14px/1.55 "Segoe UI Variable","Segoe UI",system-ui,sans-serif;background:var(--bg);color:var(--txt);display:grid;grid-template-columns:240px 1fr;overflow:hidden}
button{font:inherit;cursor:pointer;border:0;color:inherit;background:none}
aside{background:var(--bg2);border-right:1px solid var(--line);padding:18px 14px;display:flex;flex-direction:column;gap:4px}
.brand{display:flex;gap:11px;align-items:center;padding:2px 8px 18px}
.brand b{font-size:16px;letter-spacing:.16em}
.brand small{display:block;color:var(--mut);font-size:11px;letter-spacing:0;font-weight:400}
nav{display:flex;flex-direction:column;gap:2px}
nav button{display:flex;align-items:center;gap:11px;text-align:left;padding:9px 10px;border-radius:10px;color:var(--mut);transition:.15s}
nav button:hover{background:var(--card);color:var(--txt)}
nav i{font-style:normal;width:26px;height:26px;border-radius:8px;background:var(--card);display:grid;place-items:center;font-size:14px}
.sp{flex:1}
.meters{padding:12px;border:1px solid var(--line);border-radius:12px;background:var(--panel)}
.meters .bar{margin:4px 0}
.bar{display:grid;grid-template-columns:62px 1fr 38px;align-items:center;gap:8px;font-size:12px;color:var(--mut)}
.bar i{height:6px;border-radius:6px;background:var(--line);overflow:hidden;display:block}
.bar b{display:block;height:100%;border-radius:6px;background:linear-gradient(90deg,var(--acc),var(--acc2));transition:width .6s}
.bar em{font-style:normal;text-align:right;color:var(--txt)}
main{display:flex;flex-direction:column;min-width:0;height:100vh}
header{display:flex;align-items:center;justify-content:space-between;padding:15px 28px;border-bottom:1px solid var(--line);background:var(--bg2)}
header h1{font-size:15px;font-weight:600}
header small{color:var(--mut);display:block;font-weight:400;font-size:12px}
#pill{display:none;align-items:center;gap:8px;padding:5px 12px;border-radius:99px;font-size:12px;font-weight:600;background:var(--card);border:1px solid var(--line)}
#pill::before{content:"";width:8px;height:8px;border-radius:50%;background:currentColor;animation:p 1.4s infinite}
@keyframes p{50%{opacity:.25}}
#chat{flex:1;overflow:auto;padding:24px 28px;display:flex;flex-direction:column;gap:14px}
#chat::-webkit-scrollbar{width:10px}#chat::-webkit-scrollbar-thumb{background:var(--line);border-radius:8px}
.msg{max-width:min(760px,82%);padding:11px 16px;border-radius:18px;white-space:pre-wrap;word-wrap:break-word;animation:in .25s}
@keyframes in{from{opacity:0;transform:translateY(6px)}}
.msg.s{background:var(--panel);border:1px solid var(--line);border-top-left-radius:5px;align-self:flex-start}
.msg.u{background:linear-gradient(135deg,var(--acc),var(--acc2));color:#fff;border-top-right-radius:5px;align-self:flex-end}
.msg.alerta{border-color:var(--warn)}.msg.erro{border-color:var(--err);color:var(--err)}
.qr{display:flex;gap:8px;margin-top:12px}
.qr button{padding:7px 18px;border-radius:99px;background:var(--acc);color:#04202a;font-weight:600}
.qr button.g{background:var(--card);color:var(--txt);border:1px solid var(--line)}
.cards{display:flex;flex-direction:column;gap:10px;max-width:860px;width:100%}
.card{display:flex;gap:14px;padding:12px;border-radius:14px;background:var(--panel);border:1px solid var(--line);cursor:pointer;transition:.18s}
.card:hover{transform:translateY(-2px);border-color:var(--acc);box-shadow:0 8px 24px #0004}
.th{flex:0 0 128px;height:96px;border-radius:10px;background:var(--card) center/cover no-repeat;display:grid;place-items:center;font-size:34px;font-weight:700;color:var(--mut)}
.th.ok{font-size:0}
.tx{min-width:0;display:flex;flex-direction:column;gap:3px}
.ti{font-weight:600;color:var(--acc);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.si{font-size:12px;color:var(--mut)}
.rs{font-size:13px;color:var(--txt);opacity:.82;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(168px,1fr));gap:10px;max-width:860px;width:100%}
.grid .card{flex-direction:column;padding:8px;gap:6px}
.grid .th{flex:none;width:100%;height:118px}
.hero{max-width:860px;width:100%;border-radius:20px;padding:22px 24px;border:1px solid var(--line);background:radial-gradient(900px 260px at 0 0,#22d3ee22,transparent),radial-gradient(700px 260px at 100% 0,#6366f122,transparent),var(--panel);animation:in .3s}
.hh{display:flex;justify-content:space-between;gap:18px;align-items:center;flex-wrap:wrap}
.hs{font-size:22px;font-weight:700}.hd{color:var(--mut);text-transform:capitalize}
.wx{display:flex;align-items:center;gap:14px;padding:10px 16px;border-radius:16px;background:var(--card);border:1px solid var(--line)}
.tp{font-size:38px;font-weight:700;line-height:1}
.wd{font-weight:600;text-transform:capitalize}.wd small{display:block;color:var(--mut);font-weight:400;font-size:12px;text-transform:none}
.tips,.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.tips span,.chips span{padding:6px 12px;border-radius:99px;background:var(--card);border:1px solid var(--line);font-size:13px}
.chips{margin-top:6px}.chips b{color:var(--acc)}
.sec{margin-top:18px}.sec h4{font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--mut);margin-bottom:8px}
.sec ul{margin:8px 0 0 18px;color:var(--warn)}
.sec .bar{margin:6px 0;grid-template-columns:90px 1fr 42px}
.nw{display:flex;justify-content:space-between;gap:14px;padding:9px 12px;border-radius:10px;cursor:pointer;transition:.15s}
.nw:hover{background:var(--card)}.nw span{color:var(--acc);font-weight:500}.nw small{color:var(--mut);white-space:nowrap}
.dica p{padding:12px 14px;border-radius:12px;background:var(--card);border-left:3px solid var(--acc2)}
footer{padding:10px 28px 18px;background:var(--bg)}
.sug{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}
.sug button{padding:5px 12px;border-radius:99px;background:var(--panel);border:1px solid var(--line);font-size:12px;color:var(--mut);transition:.15s}
.sug button:hover{color:var(--txt);border-color:var(--acc)}
.box{display:flex;gap:10px;align-items:flex-end;padding:8px 8px 8px 16px;border-radius:18px;background:var(--panel);border:1px solid var(--line);transition:.15s}
.box:focus-within{border-color:var(--acc);box-shadow:0 0 0 3px #22d3ee22}
textarea{flex:1;resize:none;border:0;outline:0;background:none;color:var(--txt);font:inherit;max-height:140px;padding:8px 0}
#go{width:40px;height:40px;border-radius:12px;background:linear-gradient(135deg,var(--acc),var(--acc2));color:#fff;font-size:18px}
#off{position:fixed;inset:0;display:none;place-items:center;background:#000a;color:#fff;font-size:16px;z-index:9}
@media (max-width:760px){body{grid-template-columns:1fr}aside{display:none}}
</style></head><body>
<aside>
 <div class="brand"><svg width="34" height="34" viewBox="0 0 34 34"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#22d3ee"/><stop offset="1" stop-color="#6366f1"/></linearGradient></defs><circle cx="17" cy="17" r="14.5" fill="none" stroke="url(#g)" stroke-width="3"/><circle cx="17" cy="17" r="7" fill="none" stroke="url(#g)" stroke-width="2.5"/><circle cx="17" cy="17" r="2.6" fill="#22d3ee"/></svg><div><b>SENTINEL</b><small>3.0 beta · local</small></div></div>
 <nav>
  <button onclick="enviar('resumo')"><i>☀️</i>Resumo do dia</button>
  <button onclick="enviar('diagnostico')"><i>🩺</i>Diagnóstico</button>
  <button onclick="enviar('processos')"><i>⚙️</i>Processos</button>
  <button onclick="enviar('noticias')"><i>📰</i>Novidades</button>
  <button onclick="enviar('apps')"><i>🧩</i>Meus apps</button>
  <button onclick="enviar('limpar temporarios')"><i>🧹</i>Limpar PC</button>
  <button onclick="enviar('permissao')"><i>🛡️</i>Permissões</button>
  <button onclick="enviar('melhorias')"><i>🔧</i>Melhorias</button>
  <button onclick="enviar('ajuda')"><i>❔</i>Ajuda</button>
 </nav>
 <div class="sp"></div>
 <div class="meters"><div class="bar"><span>CPU</span><i><b id="mc" style="width:0"></b></i><em id="tc">0%</em></div><div class="bar"><span>RAM</span><i><b id="mr" style="width:0"></b></i><em id="tr">0%</em></div></div>
</aside>
<main>
 <header><h1>Conversa<small>Tudo roda no seu PC</small></h1><span id="pill"></span></header>
 <div id="chat"></div>
 <footer>
  <div class="sug"><button onclick="pre('pesquisar ')">Pesquisar</button><button onclick="pre('imagens ')">Imagens</button><button onclick="pre('noticias ')">Notícias</button><button onclick="pre('abrir ')">Abrir</button><button onclick="enviar('sobre')">Sobre</button></div>
  <div class="box"><textarea id="in" rows="1" placeholder="Escreva um comando ou peça algo…  (erros de digitação tudo bem)" autofocus></textarea><button id="go" onclick="enviar()" title="Enviar">➤</button></div>
 </footer>
</main>
<div id="off">O Sentinel foi encerrado. Pode fechar esta janela.</div>
<script>
const T="__TOKEN__",$=s=>document.querySelector(s),chat=$("#chat"),inp=$("#in");
const esc=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function api(p,b){const o={headers:{"X-Token":T,"Content-Type":"application/json"}};if(b!==undefined){o.method="POST";o.body=JSON.stringify(b)}const r=await fetch(p,o);return r.json()}
function div(c,h){const d=document.createElement("div");d.className=c;d.innerHTML=h;return d}
function add(el){const p=chat.scrollHeight-chat.scrollTop-chat.clientHeight<160;chat.appendChild(el);if(p)chat.scrollTop=chat.scrollHeight}
function fit(){inp.style.height="auto";inp.style.height=Math.min(inp.scrollHeight,140)+"px"}
function pre(t){inp.value=t;inp.focus();fit()}
function enviar(t){t=(t==null?inp.value:t).trim();if(!t)return;inp.value="";fit();api("/api/enviar",{texto:t})}
inp.addEventListener("input",fit);
inp.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();enviar()}});
chat.addEventListener("click",e=>{const a=e.target.closest("[data-u]");if(a)api("/api/abrir",{url:a.dataset.u})});
const ini=s=>esc((s||"?")[0].toUpperCase());
function cartoes(l){return div("cards",l.map(i=>`<div class="card" data-u="${esc(i.url)}"><div class="th" id="t${i.i}">${ini(i.site)}</div><div class="tx"><div class="ti">${esc(i.titulo)}</div><div class="si">${esc(i.site)}</div><div class="rs">${esc(i.resumo)}</div></div></div>`).join(""))}
function grade(l){return div("grid",l.map(i=>`<div class="card" data-u="${esc(i.url)}"><div class="th" id="t${i.i}">${ini(i.site)}</div><div class="si">${esc(i.site)}</div></div>`).join(""))}
const bar=(n,v)=>`<div class="bar"><span>${n}</span><i><b style="width:${Math.min(100,v)}%"></b></i><em>${Math.round(v)}%</em></div>`;
function resumo(d){const c=d.clima;let h=`<div class="hero"><div class="hh"><div><div class="hs">${esc(d.saudacao)}</div><div class="hd">${esc(d.data)}</div></div>`;
 if(c)h+=`<div class="wx"><div class="tp">${c.temp}°</div><div class="wd">${esc(c.desc)}<small>sensação ${c.sens}° · máx ${c.max}° · mín ${c.min}° · chuva ${c.chuva}%</small></div></div>`;
 h+=`</div>`;
 if(d.clima_dicas&&d.clima_dicas.length)h+=`<div class="tips">${d.clima_dicas.map(t=>`<span>${esc(t)}</span>`).join("")}</div>`;
 h+=`<div class="sec"><h4>Seu PC</h4>${bar("CPU",d.pc.cpu)}${bar("RAM",d.pc.ram)}${Object.entries(d.pc.discos).slice(0,3).map(([k,v])=>bar("Disco "+esc(k),100-v)).join("")}`;
 if(d.pc.sugestoes.length)h+=`<ul>${d.pc.sugestoes.map(s=>`<li>${esc(s)}</li>`).join("")}</ul>`;
 h+=`</div>`;
 if(d.ontem.length)h+=`<div class="sec"><h4>Ontem você usou</h4><div class="chips">${d.ontem.map(o=>`<span>${esc(o.nome)} <b>${esc(o.tempo)}</b></span>`).join("")}</div></div>`;
 if(d.noticias.length)h+=`<div class="sec"><h4>Novidades pra você</h4>${d.noticias.map(n=>`<a class="nw" data-u="${esc(n.url)}"><span>${esc(n.titulo)}</span><small>${esc(n.site)}</small></a>`).join("")}</div>`;
 h+=`<div class="sec dica"><h4>Dica do dia</h4><p>${esc(d.dica)}</p></div></div>`;return div("",h)}
function render(e){
 if(e.t==="usuario")add(div("msg u",esc(e.texto)));
 else if(e.t==="msg"){const d=div("msg s "+(e.tag||""),esc(e.texto));if(/\(sim \/ n[aã]o\)/i.test(e.texto))d.appendChild(div("qr",'<button onclick="enviar(\'sim\')">Sim</button><button class="g" onclick="enviar(\'não\')">Não</button>'));add(d)}
 else if(e.t==="cartoes")add(cartoes(e.itens));
 else if(e.t==="grade")add(grade(e.itens));
 else if(e.t==="resumo")add(resumo(e.dados));
 else if(e.t==="thumb"){const el=document.getElementById("t"+e.i);if(el){el.style.backgroundImage="url("+e.src+")";el.classList.add("ok");el.textContent=""}}
 else if(e.t==="limpar")chat.innerHTML="";
 else if(e.t==="indicador"){const p=$("#pill");p.style.display=e.texto?"inline-flex":"none";p.textContent=e.texto;p.style.color=e.cor==="ciano"?"var(--acc)":"var(--err)"}
}
let desde=0,falhas=0;
async function tick(){try{const r=await api("/api/eventos?desde="+desde);desde=r.ultimo;r.eventos.forEach(render);falhas=0;$("#off").style.display="none"}catch(e){if(++falhas>6)$("#off").style.display="grid"}setTimeout(tick,document.hidden?1500:450)}
async function status(){try{const s=await api("/api/status");$("#mc").style.width=s.cpu+"%";$("#mr").style.width=s.ram+"%";$("#tc").textContent=Math.round(s.cpu)+"%";$("#tr").textContent=Math.round(s.ram)+"%"}catch(e){}setTimeout(status,2000)}
tick();status();
</script></body></html>
"""
