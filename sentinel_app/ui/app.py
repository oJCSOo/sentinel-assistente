# -*- coding: utf-8 -*-
"""
SENTINEL — assistente pessoal local para Windows.

Este módulo contém a interface Tkinter, a bandeja e o laço de comandos.
Rodar:  python sentinel.py        (ou o Sentinel.exe gerado pelo build_exe.bat)
"""
import sys, os, re, io, time, difflib, queue, threading, subprocess, datetime, webbrowser
from concurrent.futures import ThreadPoolExecutor
import tkinter as tk
import psutil
from .. import core as nucleo
from ..platform import windows as sistema
from ..tools import web as busca
from ..tools import registry as ferramentas
from ..ai import ollama as cerebro
from ..ai import provider as ia
from ..game import catalog as jogos
from ..core import audit
from ..core import identidade
from ..core import memoria
from ..core import contexto
from . import visual
from ..core import (APP, VERSAO, norm, log, saudacao, nivel, fmt_tempo, hoje, NIVEIS,
                    PERMISSOES_DESC, PASTA, ARQ_CONFIG, PASTA_CACHE, ARQ_LOG, PORTA_INSTANCIA)

BG = "#03060a"
SIDE = "#05090f"
PAINEL = "#04080d"
CARD = "#0a121b"
LINE = "#101d2b"
HOVER = "#0b1723"
CIANO = "#00e5ff"
CIANO2 = "#5eead4"
TXT = "#dbe7f3"
MUTED = "#647d94"
ALERTA = "#f5b942"
ERRO = "#ff5f6d"
OK = "#22c55e"
PLACEHOLDER = "Fale comigo..."
SIM = {"sim", "s", "yes", "y", "claro", "pode", "ok", "confirmo", "bora"}
NAO = {"nao", "n", "no", "cancelar", "cancela", "agora nao"}
CMDS = ["pesquisar", "pesquisa", "busca", "buscar", "procura", "procurar", "imagem", "imagens", "foto", "fotos",
        "noticia", "noticias", "novidade", "novidades", "ler", "resumir", "abrir", "fechar", "encerrar", "executar",
        "dicas", "app", "apps", "permissao", "permissoes", "bloquear", "liberar", "bloqueios", "meunome", "observar",
        "modelo", "provedor", "modo", "ajuda", "sobre", "ia", "atalho", "autostart", "config", "recarregar", "hora", "data", "processos",
        "erros", "inicio", "diagnostico", "limpar", "sair", "esquecer", "registro", "auditoria"]
MULTI = ["limpar temporarios", "esquecer tudo", "registro on", "registro off", "observar parar",
         "autostart on", "autostart off", "autostart status"]
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]

AJUDA = """O que eu sei fazer:

  diagnostico | processos | erros | inicio      saúde do PC
  limpar temporarios                           apaga lixo (com sua permissão)
  pesquisar <termo> | imagens <termo>          resultados com imagem; clique pra abrir
  noticias [assunto]                           novidades (sem assunto: do que você mais usa)
  ler <n|url> | resumir <n|url>                lê (ou resume, se a IA local estiver ligada)
  abrir <n|site|programa> | fechar <pid|nome>
  executar <comando do Windows>
  apps | app <exe> <sempre|perguntar|nunca>    programas que você usa e ajuda por programa
  dicas <programa>
  observar | observar parar                    observar a tela de um programa (sempre pergunto antes)
  permissao [acao nivel]                       você manda: sempre | perguntar | nunca
  bloquear <termo> | liberar <termo> | bloqueios
  meunome <nome> | registro on/off | esquecer tudo
  auditoria                                    últimas ações que eu executei
  sobre | ia | modelo texto|visao <nome>
  autostart on/off | atalho | config | recarregar | hora | data | limpar | sair

Fechar a janela só esconde o Sentinel na bandeja."""

COMANDOS_IA = ("pesquisar <termo>\nimagens <termo>\nnoticias <assunto>\ndiagnostico\nprocessos\nerros\n"
               "inicio\napps\nabrir <site ou programa>\nlimpar temporarios\nhora\ndata")


class App:
    def __init__(self, cfg, perfil, minimizado, sock):
        self.cfg, self.perfil, self.sock = cfg, perfil, sock
        self.q = queue.Queue()
        self.parar = threading.Event()
        self.aguardando = None
        self.resultados = []
        self.historico, self.pos_hist = [], 0
        self.conversa = memoria.recentes(10)
        self.visivel, self.tray = True, None
        self.fotos, self.tiles = [], {}
        self.pool = ThreadPoolExecutor(max_workers=4)
        self.fg_exe, self.ultimo_visto, self.sessoes = None, {}, {}
        self.obs = self.lol = None
        primeira = not perfil["nome"]
        self.minimizado = minimizado and not primeira

        self.root = tk.Tk()
        self.root.title(f"{APP} {VERSAO}")
        self.root.minsize(1024, 640)
        self.root.configure(bg=BG)
        try:
            from PIL import ImageTk
            self._ico = ImageTk.PhotoImage(sistema.desenhar_icone(64))
            self.root.iconphoto(True, self._ico)
        except Exception:
            pass
        self._montar_ui()
        self.root.update_idletasks()
        self._ocupar_tela()
        self.root.after(500, self._ph_restaurar)
        self._barra_titulo_escura()
        self._iniciar_tray()
        self.root.protocol("WM_DELETE_WINDOW", self.fechar_janela)
        busca.limpar_cache()

        # Bloqueio por identidade: só o orbe aparece até a senha conferir.
        if not identidade.liberado():
            self._mostrar_splash()

        for alvo in (self._ouvir_instancias, self._monitor_pc, self._monitor_apps):
            threading.Thread(target=alvo, daemon=True).start()
        if self.minimizado and self.tray:
            self.root.withdraw()
            self.visivel = False
        threading.Thread(target=self._inicio, daemon=True).start()
        self.root.after(150, self._poll)
        self.root.after(2000, self._atualizar_status)

    # ================= interface =================
    def _montar_ui(self):
        visual.montar(self)

    def _ocupar_tela(self):
        """Abre maximizado no tamanho real da tela."""
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        try:
            self.root.state("zoomed")
        except Exception:
            pass
        self.root.update_idletasks()
        ok = (self.root.winfo_width() >= int(sw * 0.9)
              and self.root.winfo_x() <= 2 and self.root.winfo_y() <= 2)
        if not ok:
            self.root.geometry(f"{sw}x{sh}+0+0")



    # ---------- splash de identidade (orbe + desbloqueio) ----------
    def _mostrar_splash(self):
        """Cobre a janela com o orbe até a senha conferir. Sem 'OK': digita e entra."""
        self.splash = tk.Frame(self.root, bg="#03060a")
        self.splash.place(x=0, y=0, relwidth=1, relheight=1)
        self.splash.lift()
        self._splash_raio = 58.0
        self._splash_ang = 0.0
        self._splash_estado = "digite a senha"
        self._splash_cor = "#5ef3ff"

        self.splash_cv = tk.Canvas(self.splash, bg="#03060a", highlightthickness=0, bd=0)
        self.splash_cv.place(x=0, y=0, relwidth=1, relheight=1)
        self.splash_cv.bind("<Configure>", lambda _e: self._splash_desenhar())
        self.splash_cv.bind("<Button-1>", lambda _e: self.splash_ent.focus_set())

        self.splash_ent = tk.Entry(self.splash, show="\u2022", bd=0, relief="flat",
                                   bg="#0a1420", fg="#eaf6ff", insertbackground="#5ef3ff",
                                   font=("Consolas", 14), justify="center", width=24,
                                   highlightthickness=1, highlightbackground="#1d3a4a",
                                   highlightcolor="#5ef3ff")
        self.splash_ent.place(x=0, y=0, anchor="center")
        self.splash_ent.bind("<Return>", lambda _e: self._splash_liberar())
        self.splash_ent.bind("<Escape>", lambda _e: self.splash_ent.delete(0, "end"))

        self._splash_desenhar()
        self.splash_ent.focus_set()
        self._splash_job = self.root.after(40, self._splash_animar)

    def _splash_desenhar(self):
        cv = getattr(self, "splash_cv", None)
        if cv is None:
            return
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 10 or h < 10:
            return
        cv.delete("all")
        cx, cy = w / 2, h * 0.45
        raio = self._splash_raio
        # halo em camadas (quanto mais longe, mais escuro)
        for k in range(8, 0, -1):
            f = k / 8
            cor = "#%02x%02x%02x" % (int(6 + 22 * (1 - f)), int(20 + 60 * (1 - f)), int(30 + 80 * (1 - f)))
            cv.create_oval(cx - raio - k * 9, cy - raio - k * 9, cx + raio + k * 9, cy + raio + k * 9,
                           outline=cor, width=1)
        cv.create_oval(cx - raio, cy - raio, cx + raio, cy + raio,
                       outline=self._splash_cor, width=2)
        cv.create_arc(cx - raio - 16, cy - raio - 16, cx + raio + 16, cy + raio + 16,
                      start=self._splash_ang, extent=110, style="arc",
                      outline=self._splash_cor, width=3)
        cv.create_arc(cx - raio - 16, cy - raio - 16, cx + raio + 16, cy + raio + 16,
                      start=self._splash_ang + 180, extent=70, style="arc",
                      outline="#2c8fa8", width=2)
        cv.create_text(cx, cy, text="S", fill=self._splash_cor, font=("Consolas", 34, "bold"))
        cv.create_text(cx, cy - raio - 56, text="S E N T I N E L", fill="#9fe9ff",
                       font=("Consolas", 16, "bold"))
        cv.create_text(cx, cy + raio + 46, text=self._splash_estado, fill="#7f93a8",
                       font=("Consolas", 10))
        cv.create_text(cx, cy + raio + 70, text="ENTER para liberar  \u00b7  ESC limpa",
                       fill="#3d4c5c", font=("Consolas", 9))
        ent = getattr(self, "splash_ent", None)
        if ent is not None:
            ent.place_configure(x=int(cx), y=int(cy + raio + 116))

    def _splash_animar(self):
        if not getattr(self, "splash", None):
            return
        self._splash_ang = (self._splash_ang + 6) % 360
        self._splash_desenhar()
        self._splash_job = self.root.after(40, self._splash_animar)

    def _splash_liberar(self):
        senha = self.splash_ent.get()
        if not senha:
            return
        self.splash_ent.delete(0, "end")
        if identidade.liberar(senha):
            self._splash_estado = "acesso liberado"
            self._splash_cor = "#49f7c4"
            log("identidade confirmada pela interface")
            self._desbloquear(0)
        else:
            self._splash_estado = "senha incorreta"
            self._splash_cor = "#ff6b7a"
            log("tentativa de senha incorreta na interface")
            self._splash_desenhar()
            self.root.after(1200, self._splash_repor)

    def _splash_repor(self):
        if not getattr(self, "splash", None):
            return
        self._splash_estado = "digite a senha"
        self._splash_cor = "#5ef3ff"
        self._splash_desenhar()

    def _desbloquear(self, passo):
        """Animação: o anel nasce no orbe e abre a tela."""
        if not getattr(self, "splash", None):
            return
        cv, w, h = self.splash_cv, self.splash_cv.winfo_width(), self.splash_cv.winfo_height()
        if passo == 0:
            try:
                self.root.after_cancel(self._splash_job)
            except Exception:
                pass
            self._raio_final = ((w / 2) ** 2 + (h / 2) ** 2) ** 0.5
        passos = 14
        f = passo / passos
        raio = 58 + (self._raio_final - 58) * (f ** 0.55)
        cv.delete("all")
        cor = "#49f7c4" if passo < passos else "#0b1a20"
        cv.create_oval(w / 2 - raio, h / 2 - raio, w / 2 + raio, h / 2 + raio,
                       outline=cor, width=max(1, int(6 * (1 - f))))
        if passo < passos:
            self.root.after(28, lambda: self._desbloquear(passo + 1))
        else:
            self.splash.destroy()
            self.splash = None
            self.entrada.focus_set()
            self._escrever("Bem-vindo, " + (self.perfil.get("nome") or "chefe") + ".", "sentinel")

    def _barra_titulo_escura(self):
        """Deixa a barra de título do Windows no tom escuro (Win10/11)."""
        if os.name != "nt":
            return
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetAncestor(self.root.winfo_id(), 2)  # GA_ROOT
            ativo = ctypes.c_int(1)
            for atributo in (20, 19):  # 20 = Win11/10 novo, 19 = Win10 antigo
                try:
                    if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                            hwnd, atributo, ctypes.byref(ativo), ctypes.sizeof(ativo)) == 0:
                        break
                except Exception:
                    continue
        except Exception:
            pass

    # ---------- rolagem própria (fina e escura) ----------
    def _rolagem(self, first, last):
        self._rol_first, self._rol_last = float(first), float(last)
        self._desenhar_rolagem()

    def _desenhar_rolagem(self):
        h = self.rol.winfo_height()
        if h < 20:
            return
        if self._rol_last - self._rol_first >= 0.999:
            self.rol.itemconfigure(self.rol_thumb, state="hidden")
            return
        self.rol.itemconfigure(self.rol_thumb, state="normal")
        y1 = self._rol_first * h
        y2 = self._rol_last * h
        if y2 - y1 < 22:
            y2 = y1 + 22
        y1 = max(1, min(y1, h - 24))
        y2 = min(h - 1, max(y2, y1 + 22))
        self.rol.coords(self.rol_thumb, 2, y1, 8, y2)

    def _rol_mover(self, y):
        h = self.rol.winfo_height()
        if h < 20:
            return
        alt = (self._rol_last - self._rol_first) * h
        frac = (y - alt / 2) / max(1, h - alt)
        self.chat.yview_moveto(max(0.0, min(1.0, frac)))

    def _rol_clique(self, evento):
        self._rol_mover(evento.y)

    def _rol_arrasto(self, evento):
        self._rol_mover(evento.y)

    def _ph_entrar(self, _=None):
        try:
            self.caixa.config(highlightbackground=CIANO)
        except Exception:
            pass

    def _ph_digitar(self, _=None):
        """Some com o placeholder só quando a pessoa começa a digitar."""
        if self._ph_ativo:
            self.entrada.delete(0, "end")
            self.entrada.config(fg=TXT)
            self._ph_ativo = False

    def _ph_sair(self, _=None):
        try:
            self.caixa.config(highlightbackground=LINE)
        except Exception:
            pass
        self._ph_restaurar()

    def _ph_restaurar(self):
        if not self.entrada.get().strip():
            self.entrada.delete(0, "end")
            self.entrada.insert(0, PLACEHOLDER)
            self.entrada.config(fg=MUTED)
            self._ph_ativo = True

    def _escrever(self, texto, tag="sentinel"):
        t = self.chat
        t.config(state="normal")
        if tag == "usuario":
            t.insert("end", "  " + texto + "  \n", tag)
        else:
            nome = {"sentinel": "SENTINEL", "alerta": "ALERTA", "erro": "ERRO"}.get(tag, "")
            if nome:
                t.insert("end", nome + "\n", "meta")
            t.insert("end", "  " + texto + "  \n", tag)
        t.config(state="disabled")
        t.see("end")

    # ---------- resposta em tempo real (streaming) ----------
    def _stream_abrir(self):
        if getattr(self, "_stream_on", False):
            return
        t = self.chat
        t.config(state="normal")
        t.insert("end", "SENTINEL\n", "meta")
        t.insert("end", "  ", "sentinel")
        t.config(state="disabled")
        t.see("end")
        self._stream_on = True

    def _escrever_stream(self, pedaco):
        self._stream_abrir()
        t = self.chat
        t.config(state="normal")
        t.insert("end", pedaco, "sentinel")
        t.config(state="disabled")
        t.see("end")

    def _stream_fechar(self):
        if not getattr(self, "_stream_on", False):
            return
        t = self.chat
        t.config(state="normal")
        t.insert("end", "  \n", "sentinel")
        t.config(state="disabled")
        t.see("end")
        self._stream_on = False

    def _pedaco(self, texto):
        """Chamado pela thread da IA: manda o pedaço para a interface."""
        self.q.put(("stream", texto))

    def _hist(self, d):
        if self.historico:
            self.pos_hist = max(0, min(len(self.historico), self.pos_hist + d))
            self.entrada.delete(0, "end")
            self.entrada.config(fg=TXT)
            self._ph_ativo = False
            if self.pos_hist < len(self.historico):
                self.entrada.insert(0, self.historico[self.pos_hist])
        return "break"

    def _atualizar_status(self):
        try:
            visual.atualizar_status(self)
        except Exception as e:
            log(f"status: {e!r}")
        self.root.after(1500, self._atualizar_status)

    def _indicador(self, texto, cor=ERRO):
        self.ui(lambda: visual.indicador(self, texto, cor))

    # ================= fila / thread-safe =================
    def ui(self, fn, *a):
        self.q.put(("fn", fn, a))

    def dizer(self, texto, tag="sentinel"):
        self.q.put(("msg", texto, tag))

    def _poll(self):
        try:
            while True:
                it = self.q.get_nowait()
                if it[0] == "msg":
                    self._escrever(it[1], it[2])
                elif it[0] == "stream":
                    self._escrever_stream(it[1])
                elif it[0] == "stream_fim":
                    self._stream_fechar()
                elif it[0] == "fn":
                    try:
                        it[1](*it[2])
                    except Exception as e:
                        log(f"ui: {e!r}")
                elif it[0] == "mostrar":
                    self.mostrar()
                elif it[0] == "cmd":
                    self.mostrar()
                    self.rodar_comando(it[1])
                elif it[0] == "sair":
                    self.sair()
                    return
        except queue.Empty:
            pass
        self.root.after(150, self._poll)

    def _seguro(self, fn, *a):
        try:
            fn(*a)
        except Exception as e:
            log(f"callback: {e!r}")
            self.dizer(f"Deu erro: {e}", "erro")

    # ================= bandeja / janela =================
    def _iniciar_tray(self):
        try:
            import pystray
            menu = pystray.Menu(
                pystray.MenuItem("Abrir Sentinel", lambda i, it: self.q.put(("mostrar",)), default=True),
                pystray.MenuItem("Diagnóstico agora", lambda i, it: self.q.put(("cmd", "diagnostico"))),
                pystray.MenuItem("Parar observação", lambda i, it: self.q.put(("cmd", "observar parar"))),
                pystray.MenuItem("Sair", lambda i, it: self.q.put(("sair",))))
            self.tray = pystray.Icon(APP, sistema.desenhar_icone(64), APP, menu)
            self.tray.run_detached()
        except Exception as e:
            log(f"sem bandeja: {e}")
            self.tray = None

    def mostrar(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.visivel = True
        self.entrada.focus_set()

    def fechar_janela(self):
        if self.tray:
            self.root.withdraw()
            self.visivel = False
        else:
            self.sair()

    def sair(self):
        self.parar.set()
        for s in (self.obs, self.lol):
            if s:
                s["stop"].set()
        try:
            if self.tray:
                self.tray.stop()
            self.sock.close()
        except Exception:
            pass
        nucleo.salvar_perfil(self.perfil)
        self.root.destroy()

    def _ouvir_instancias(self):
        while not self.parar.is_set():
            try:
                c, _ = self.sock.accept()
                c.close()
                self.q.put(("mostrar",))
            except OSError:
                return

    # ================= popups (perguntas e dicas) =================
    def _popup(self, titulo, texto, opcoes, cb, padrao, tempo):
        top = tk.Toplevel(self.root)
        top.overrideredirect(True)
        top.attributes("-topmost", True)
        top.configure(bg=CIANO)
        m = tk.Frame(top, bg=PAINEL)
        m.pack(padx=2, pady=2)
        tk.Label(m, text=titulo, fg=CIANO, bg=PAINEL, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=(10, 2))
        tk.Label(m, text=texto, fg=TXT, bg=PAINEL, font=("Segoe UI", 10), wraplength=360,
                 justify="left").pack(anchor="w", padx=12)
        linha = tk.Frame(m, bg=PAINEL)
        linha.pack(fill="x", padx=10, pady=10)
        feito = {"v": False}

        def fechar(valor):
            if feito["v"]:
                return
            feito["v"] = True
            try:
                top.destroy()
            except Exception:
                pass
            if cb and valor is not None:
                threading.Thread(target=self._seguro, args=(cb, valor), daemon=True).start()

        for rot, val in opcoes:
            tk.Button(linha, text=rot, command=lambda v=val: fechar(v), bg=CARD, fg=CIANO, bd=0,
                      font=("Segoe UI", 9, "bold"), padx=10, pady=4, cursor="hand2").pack(side="left", padx=4)
        top.update_idletasks()
        w, h = top.winfo_reqwidth(), top.winfo_reqheight()
        top.geometry(f"+{top.winfo_screenwidth() - w - 24}+{top.winfo_screenheight() - h - 80}")
        top.after(tempo * 1000, lambda: fechar(padrao))

    def perguntar(self, titulo, texto, opcoes, cb, padrao=None, tempo=45):
        self.dizer(f"[pergunta] {texto}", "alerta")
        self.ui(self._popup, titulo, texto, opcoes, cb, padrao, tempo)

    def dica(self, texto, titulo="Sentinel"):
        self.dizer("Dica: " + texto, "alerta")
        self.ui(self._popup, titulo, texto, [("Ok", "ok")], None, None, 14)

    # ================= cartões, imagens, links =================
    def _foto(self, png):
        from PIL import Image, ImageTk
        return ImageTk.PhotoImage(Image.open(io.BytesIO(png)))

    def _tile(self, site):
        if site not in self.tiles:
            self.tiles[site] = self._foto(busca.tile_png(site))
        return self.tiles[site]

    def _rolar(self, e):
        self.chat.yview_scroll(int(-e.delta / 120), "units")

    def abrir_url(self, url):
        if busca.bloqueado(url, self.cfg):
            return self.dizer("Esse site está nos seus bloqueios.", "erro")
        if nivel(self.cfg, "abrir_sites") == "nunca":
            return self.dizer("Abrir sites está em 'nunca' nas suas permissões.", "erro")
        webbrowser.open(url)

    def _mostrar_cartoes(self, itens):
        larg = self.chat.winfo_width()
        larg = larg - 230 if larg > 520 else 460
        self.chat.config(state="normal")
        for it in itens:
            card = tk.Frame(self.chat, bg=CARD, highlightbackground="#243242", highlightthickness=1, cursor="hand2")
            lbl = tk.Label(card, bg=CARD, bd=0, image=self._tile(it.get("site") or "?"))
            lbl.pack(side="left", padx=8, pady=8)
            corpo = tk.Frame(card, bg=CARD)
            corpo.pack(side="left", fill="both", expand=True, padx=(0, 10), pady=8)
            ws = [card, lbl, corpo]
            for txt, cor, fonte in ((it["titulo"], CIANO, ("Segoe UI", 11, "bold")),
                                    (it.get("site", ""), MUTED, ("Segoe UI", 9)),
                                    ((it.get("resumo") or "")[:200], "#c3d0dd", ("Segoe UI", 10))):
                if txt:
                    w = tk.Label(corpo, text=txt, fg=cor, bg=CARD, font=fonte, wraplength=larg,
                                 justify="left", anchor="w")
                    w.pack(anchor="w", fill="x")
                    ws.append(w)
            for w in ws:
                w.bind("<Button-1>", lambda e, u=it["url"]: self.abrir_url(u))
                w.bind("<MouseWheel>", self._rolar)
            self.chat.window_create("end", window=card, pady=3)
            self.chat.insert("end", "\n")
            self.pool.submit(self._thumb, lbl, it, (128, 96))
        self.chat.config(state="disabled")
        self.chat.see("end")

    def _mostrar_grade(self, itens):
        self.chat.config(state="normal")
        fr = tk.Frame(self.chat, bg=PAINEL)
        for i, it in enumerate(itens):
            cel = tk.Frame(fr, bg=CARD, cursor="hand2")
            cel.grid(row=i // 4, column=i % 4, padx=4, pady=4)
            lbl = tk.Label(cel, bg=CARD, bd=0, image=self._tile(it.get("site") or "?"))
            lbl.pack()
            cap = tk.Label(cel, text=(it.get("site") or "")[:22], fg=MUTED, bg=CARD, font=("Segoe UI", 8))
            cap.pack()
            for w in (cel, lbl, cap):
                w.bind("<Button-1>", lambda e, u=it["url"]: self.abrir_url(u))
                w.bind("<MouseWheel>", self._rolar)
            self.pool.submit(self._thumb, lbl, it, (150, 110))
        self.chat.window_create("end", window=fr)
        self.chat.insert("end", "\n\n")
        self.chat.config(state="disabled")
        self.chat.see("end")

    def _thumb(self, lbl, it, tam):
        if not self.cfg["miniaturas"]:
            return
        png = busca.miniatura(it["img"], tam) if it.get("img") else None
        if not png and it.get("resumo") is not None:
            png = busca.miniatura_pagina(it["url"], tam)
        if png:
            self.ui(self._por_foto, lbl, png)

    def _por_foto(self, lbl, png):
        try:
            foto = self._foto(png)
            lbl.config(image=foto)
            lbl.image = foto
            self.fotos.append(foto)
        except Exception:
            pass

    # ================= entrada / confirmação / permissões =================
    def rodar_comando(self, cmd):
        self.entrada.delete(0, "end")
        self.entrada.insert(0, cmd)
        self.entrada.config(fg=TXT)
        self._ph_ativo = False
        self.enviar()

    def enviar(self):
        if self._ph_ativo:
            return
        texto = self.entrada.get().strip()
        self.entrada.delete(0, "end")
        if not texto:
            self._ph_sair()
            return
        self.root.after(60, self._ph_restaurar)
        self.historico.append(texto)
        self.pos_hist = len(self.historico)
        chave = identidade.e_chave_dono(texto)
        self._escrever("\u2022\u2022\u2022\u2022\u2022\u2022" if chave else texto, "usuario")
        if self.aguardando:
            h, self.aguardando = self.aguardando, None
            if h(texto):
                return
        n = norm(texto)
        if n == "sair":
            return self.sair()
        if n == "limpar":
            self.chat.config(state="normal")
            self.chat.delete("1.0", "end")
            self.chat.config(state="disabled")
            self.fotos.clear()
            self.conversa.clear()
            return
        rotulo = "chave de administrador" if chave else texto
        threading.Thread(target=self._executar, args=(lambda: self.responder(texto), rotulo),
                         daemon=True).start()

    def _executar(self, fn, texto=None):
        try:
            r = fn()
            audit.registrar("execucao", texto=texto, resultado="ok",
                            detalhe=r, usuario=self.perfil.get("nome"))
            if r:
                self.dizer(r)
        except PermissionError as e:
            audit.registrar("execucao", texto=texto, resultado="negado",
                            detalhe=str(e), usuario=self.perfil.get("nome"))
            self.dizer(str(e), "erro")
        except Exception as e:
            audit.registrar("execucao", texto=texto, resultado="erro",
                            detalhe=repr(e), usuario=self.perfil.get("nome"))
            log(f"comando falhou: {e!r}")
            self.dizer(f"Deu erro: {e}", "erro")

    def confirmar(self, descricao, fn):
        def h(txt):
            n = norm(txt)
            if n in SIM:
                audit.registrar("permissao", resultado="confirmado", detalhe=descricao,
                                usuario=self.perfil.get("nome"))
                threading.Thread(target=self._executar, args=(fn, descricao), daemon=True).start()
                return True
            if n in NAO:
                audit.registrar("permissao", resultado="cancelado", detalhe=descricao,
                                usuario=self.perfil.get("nome"))
                self.dizer("Cancelado.")
                return True
            return False
        self.aguardando = h
        return descricao + "\nConfirma? (sim / não)"

    def exigir(self, acao, descricao, fn):
        nv = nivel(self.cfg, acao)
        if nv == "nunca":
            audit.registrar("permissao", ferramenta=acao, nivel=nv, resultado="negado",
                            detalhe=descricao, usuario=self.perfil.get("nome"))
            return f"'{acao}' está em 'nunca'. Pra liberar: permissao {acao} perguntar"
        audit.registrar("permissao", ferramenta=acao, nivel=nv,
                        resultado="autorizado" if nv == "sempre" else "solicitado",
                        detalhe=descricao, usuario=self.perfil.get("nome"))
        return fn() if nv == "sempre" else self.confirmar(descricao, fn)

    def pref(self, exe):
        return self.perfil["apps"].setdefault(exe.lower(), {})

    # ================= início: boas-vindas e onboarding =================
    def _inicio(self):
        time.sleep(0.5)
        # Pré-carrega o modelo em segundo plano: a primeira pergunta já responde rápido.
        threading.Thread(target=cerebro.aquecer, args=(self.cfg,), daemon=True).start()
        if not self.perfil["nome"]:
            self.dizer("Oi! Eu sou o Sentinel, seu assistente local.\n"
                       "Como posso te chamar?")
            self.aguardando = self._receber_nome
            return
        self._boas_vindas()

    def _receber_nome(self, txt):
        self.perfil["nome"] = txt.strip().split("\n")[0][:30].title()
        nucleo.salvar_perfil(self.perfil)
        self.dizer(f"Prazer, {self.perfil['nome']}! Posso registrar quais programas você mais usa (só o nome do "
                   "programa e o tempo, guardado só aqui)? Com isso eu te dou dicas, novidades e aviso quando "
                   "abrir algo que eu possa ajudar. Você desliga quando quiser ('registro off'). (sim / não)")
        self.aguardando = self._receber_consentimento
        return True

    def _receber_consentimento(self, txt):
        n = norm(txt)
        self.perfil["consentimento_uso"] = n in SIM
        nucleo.salvar_perfil(self.perfil)
        self.dizer("Combinado." if n in SIM else "Tudo bem, não vou registrar nada. Se mudar de ideia: 'registro on'.")
        self.dizer("Dicas: 'permissao' mostra o que eu posso fazer sozinho; 'bloquear <termo>' define o que não "
                   "pesquiso; 'sobre' explica onde tudo fica guardado; 'ajuda' lista os comandos.")
        self._boas_vindas()
        return True

    def _boas_vindas(self):
        agora = datetime.datetime.now()
        nome = self.perfil["nome"]
        est = sistema.estado_rapido()
        L = [f"{saudacao()}, {nome}! {DIAS[agora.weekday()].capitalize()}, {agora:%d/%m}.",
             f"Seu PC agora: CPU {est['cpu']}% · RAM {est['ram']}%"
             + (f" · disco C: {est['discos'].get('C:\\', '?')}% livre" if "C:\\" in est["discos"] else "")]
        top = self._top_apps(7, 3)
        if top:
            L.append("Mais usados em 7 dias: " + ", ".join(f"{n} ({fmt_tempo(s)})" for n, s in top))
        if ia.texto_disponivel(self.cfg, cerebro):
            estado_ia = f"IA local: pronta ({self.cfg['ia']['modelo_texto']})"
        elif cerebro.status(self.cfg)["ok"]:
            estado_ia = (f"IA local: Ollama ativo, mas falta o modelo {self.cfg['ia']['modelo_texto']} "
                         "(digite 'ia')")
        else:
            estado_ia = "IA local: desligada — funciono no modo comandos (digite 'ia')"
        L.append(estado_ia)
        self.dizer("\n".join(L))
        if self.minimizado:
            self.perguntar(APP, f"{saudacao()}, {nome}! Sentinel online.", [("Abrir", "abrir")],
                           lambda v: self.q.put(("mostrar",)), None, 8)
        time.sleep(4)
        self._oferecer_novidades()

    def _top_apps(self, dias, n):
        corte = (datetime.date.today() - datetime.timedelta(days=dias)).isoformat()
        tot = {}
        for d, apps in self.perfil["uso_dias"].items():
            if d >= corte:
                for exe, s in apps.items():
                    tot[exe] = tot.get(exe, 0) + s
        ordem = sorted(tot.items(), key=lambda x: -x[1])[:n]
        return [(jogos.nome_amigavel(e), s) for e, s in ordem]

    def _interesses(self):
        t = []
        for exe, _ in sorted(self.perfil["uso"].items(), key=lambda x: -x[1])[:8]:
            i = jogos.CONHECIDOS.get(exe.lower())
            if i and i["cat"] in ("jogo", "criacao", "dev"):
                t.append(i["nome"])
        if self.perfil["buscas"]:
            t.append(self.perfil["buscas"][-1]["q"])
        vistos = []
        for x in t:
            if x not in vistos:
                vistos.append(x)
        return vistos[:3]

    def _oferecer_novidades(self):
        modo = self.cfg["novidades_ao_iniciar"]
        top = self._interesses()
        if modo == "nunca" or not top or self.perfil["novidades_data"] == hoje() or not self.cfg["ajuda_apps"]["ativa"]:
            return
        if modo == "sempre":
            return self._executar(lambda: self.cmd_noticias(""))

        def resp(v):
            if v == "sim":
                self.perfil["novidades_data"] = hoje()
                self._executar(lambda: self.cmd_noticias(""))
            elif v == "nunca":
                self.cfg["novidades_ao_iniciar"] = "nunca"
                nucleo.salvar_config(self.cfg)
        self.perguntar(APP, "Quer ver novidades sobre: " + ", ".join(top) + "?",
                       [("Ver", "sim"), ("Agora não", "nao"), ("Nunca", "nunca")], resp, "nao")

    # ================= monitor do PC =================
    def _monitor_pc(self):
        try:
            psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        except Exception:
            pass
        if self.minimizado:
            self.parar.wait(30)
        cont, ult_completo, ult_alerta = {"ram": 0, "cpu": 0}, 0, 0
        while not self.parar.is_set():
            try:
                c = self.cfg
                cpu, ram = psutil.cpu_percent(interval=1), psutil.virtual_memory().percent
                cont["ram"] = cont["ram"] + 1 if ram > c["limite_ram"] else 0
                cont["cpu"] = cont["cpu"] + 1 if cpu > c["limite_cpu"] else 0
                alerta = max(cont.values()) >= c["checagens_seguidas"]
                if alerta or time.time() - ult_completo > 6 * 3600:
                    fg = sistema.janela_ativa()
                    rel = sistema.diagnostico_completo(c, fg[0] if fg else None)
                    sistema.salvar_relatorio(rel)
                    ult_completo = time.time()
                    if alerta and time.time() - ult_alerta > c["intervalo_entre_alertas"]:
                        ult_alerta = time.time()
                        txt = rel["sugestoes"][0] if rel["sugestoes"] else "Uso alto sustentado detectado."
                        self.dizer("ALERTA: " + txt, "alerta")
                        if not self.visivel and self.tray:
                            self.tray.notify(txt[:240], APP)
                        self.propor_fechar(rel)
                    cont = {"ram": 0, "cpu": 0}
            except Exception as e:
                log(f"monitor_pc: {e!r}")
            self.parar.wait(self.cfg["intervalo_checagem"])

    def propor_fechar(self, rel=None):
        nv = nivel(self.cfg, "fechar_processos")
        if nv == "nunca":
            return
        fg = sistema.janela_ativa()
        if rel is None:
            rel = {"processos": sistema.processos_pesados(self.cfg, fg[0] if fg else None)}
        ociosos = [p for p in rel["processos"] if p["ocioso"]]
        if not ociosos:
            return
        p = ociosos[0]

        def fechar():
            try:
                psutil.Process(p["pid"]).terminate()
                self.dizer(f"{p['nome']} encerrado (liberou ~{p['ram_mb']} MB).")
            except Exception as e:
                self.dizer(f"Não consegui encerrar {p['nome']}: {e}", "erro")
        if nv == "sempre":
            return fechar()

        def resp(v):
            if v == "sim":
                fechar()
            elif v == "nunca":
                self.cfg["protegidos"].append(p["nome"].lower())
                nucleo.salvar_config(self.cfg)
                self.dizer(f"Ok, nunca mais sugiro fechar {p['nome']}.")
        self.perguntar(APP, f"'{p['nome']}' está parado usando {p['ram_mb']} MB de RAM. Fechar?",
                       [("Fechar", "sim"), ("Agora não", "nao"), ("Nunca esse", "nunca")], resp, "nao")

    # ================= monitor de programas (uso, abertura, ajuda) =================
    def _monitor_apps(self):
        ult_save = time.time()
        while not self.parar.wait(4):
            try:
                if self.perfil["consentimento_uso"] is not True:
                    continue
                j = sistema.janela_ativa()
                if not j:
                    continue
                exe = j[0]
                el = exe.lower()
                if el in jogos.IGNORAR_EXE:
                    continue
                agora = time.time()
                self.perfil["uso"][exe] = self.perfil["uso"].get(exe, 0) + 4
                dia = self.perfil["uso_dias"].setdefault(hoje(), {})
                dia[exe] = dia.get(exe, 0) + 4
                if el != self.fg_exe:
                    self.fg_exe = el
                    if agora - self.ultimo_visto.get(el, 0) > 1800:
                        self.ao_abrir(exe)
                self.ultimo_visto[el] = agora
                if el not in jogos.CONHECIDOS:
                    self.sessoes[el] = self.sessoes.get(el, 0) + 4
                    self._talvez_ajudar_desconhecido(exe)
                if agora - ult_save > 120:
                    nucleo.salvar_perfil(self.perfil)
                    ult_save = agora
            except Exception as e:
                log(f"monitor_apps: {e!r}")

    def ao_abrir(self, exe):
        info = jogos.CONHECIDOS.get(exe.lower())
        if not info or not self.cfg["ajuda_apps"]["ativa"]:
            return
        p = self.pref(exe)
        if info.get("lol"):
            if self.cfg["lol"]["ativo"] and not self.lol and p.get("acompanhar") != "nunca":
                self._perguntar_lol(exe, p)
            return
        if info["cat"] == "launcher" or p.get("ajuda") == "nunca":
            return
        if info["cat"] == "jogo" and psutil.virtual_memory().percent > 75:
            self.propor_fechar()
        if p.get("ajuda") == "sempre":
            self._dica_app(exe)
            return self._oferecer_obs(exe, info, p)
        if p.get("ultima_oferta") == hoje():
            return

        def resp(v):
            p["ultima_oferta"] = hoje()
            if v in ("sempre", "agora"):
                if v == "sempre":
                    p["ajuda"] = "sempre"
                self._dica_app(exe)
                self._oferecer_obs(exe, info, p)
            elif v == "nunca":
                p["ajuda"] = "nunca"
            nucleo.salvar_perfil(self.perfil)
        self.perguntar(APP, f"Vi que você abriu {info['nome']}. Quer dicas e ajuda com ele?",
                       [("Sim, sempre", "sempre"), ("Só agora", "agora"), ("Nunca", "nunca")], resp, "nada")

    def _dica_app(self, exe):
        r = jogos.proxima_dica(exe, self.perfil["dicas_vistas"])
        if r:
            self.perfil["dicas_vistas"] = (self.perfil["dicas_vistas"] + [r[1]])[-300:]
            self.dica(r[0], jogos.nome_amigavel(exe))

    def _oferecer_obs(self, exe, info, p):
        if not info.get("obs") or p.get("observar") == "nunca" or self.obs:
            return

        def resp(v):
            if v == "sim":
                self.iniciar_observacao(exe)
            elif v == "nunca":
                p["observar"] = "nunca"
                nucleo.salvar_perfil(self.perfil)
        self.perguntar(APP, f"Quer que eu observe a tela enquanto você usa {info['nome']}? As capturas ficam só "
                            "na memória e são analisadas pelo modelo local. Você vê um aviso vermelho enquanto "
                            "eu estiver observando.",
                       [("Sim", "sim"), ("Agora não", "nao"), ("Nunca nesse", "nunca")], resp, "nao", 60)

    def _talvez_ajudar_desconhecido(self, exe):
        cfg = self.cfg["ajuda_apps"]
        el = exe.lower()
        p = self.pref(el)
        if (not cfg["ativa"] or p.get("ajuda") == "nunca" or self.sessoes.get(el, 0) < cfg["minutos_para_oferecer"] * 60
                or p.get("ultima_oferta_desc", "") > (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
                or self.perfil.setdefault("desc_hoje", {}).get(hoje(), 0) >= cfg["max_desconhecidos_por_dia"]):
            return
        p["ultima_oferta_desc"] = hoje()
        self.perfil["desc_hoje"][hoje()] = self.perfil["desc_hoje"].get(hoje(), 0) + 1
        nome = jogos.nome_amigavel(exe)

        def resp(v):
            if v == "sim":
                self._executar(lambda: self.cmd_dicas(exe))
            elif v == "nunca":
                p["ajuda"] = "nunca"
            nucleo.salvar_perfil(self.perfil)
        self.perguntar(APP, f"Você está usando {nome} há alguns minutos. Quer que eu busque dicas e atalhos dele?",
                       [("Sim", "sim"), ("Agora não", "nao"), ("Nunca", "nunca")], resp, "nao")

    # ================= LoL =================
    def _perguntar_lol(self, exe, p):
        def resp(v):
            if v == "sim":
                self._iniciar_lol()
            elif v == "nunca":
                p["acompanhar"] = "nunca"
                nucleo.salvar_perfil(self.perfil)
        self.perguntar(APP, "Vi uma partida de League of Legends começando. Quer que eu acompanhe e dê dicas? "
                            "Uso a API oficial local do jogo: não gravo nem capturo sua tela.",
                       [("Sim", "sim"), ("Agora não", "nao"), ("Nunca", "nunca")], resp, "nao", 60)

    def _iniciar_lol(self):
        if self.lol:
            return
        self.lol = {"stop": threading.Event()}
        self._indicador("● acompanhando partida (sem captura de tela)", CIANO)
        threading.Thread(target=self._loop_lol, args=(self.lol["stop"],), daemon=True).start()

    def _loop_lol(self, stop):
        estado, ultimo, sem, ult_dica = {}, None, 0, 0
        self.dizer("Acompanhando a partida. Digite 'observar parar' pra eu parar.")
        while not stop.wait(10):
            dados = jogos.buscar_lol(self.cfg["lol"]["porta"])
            if dados:
                sem, ultimo = 0, dados
                dicas = jogos.analisar_lol(dados, estado)
                if dicas and time.time() - ult_dica > 90:
                    self.dica(dicas[0], "League of Legends")
                    ult_dica = time.time()
            else:
                sem += 1
                if (ultimo and sem >= 3) or (sem >= 6 and not sistema.processo_rodando("League of Legends.exe")):
                    break
        if ultimo:
            r = jogos.resumo_lol(ultimo)
            if r and r["min"] >= 5:
                hist = self.perfil["lol_historico"]
                self.dizer(jogos.texto_resumo_lol(r, hist), "alerta")
                self.perfil["lol_historico"] = (hist + [r])[-30:]
                nucleo.salvar_perfil(self.perfil)
        self.lol = None
        self._indicador("")

    # ================= observação de tela =================
    def iniciar_observacao(self, exe):
        st = cerebro.status(self.cfg, forcar=True)
        mv = self.cfg["ia"]["modelo_visao"]
        if not st["ok"]:
            return self.dizer("Pra observar a tela preciso do Ollama com um modelo de visão. Digite 'ia' pra ver como instalar.", "erro")
        if not cerebro.tem_modelo(self.cfg, mv):
            return self.dizer(f"Falta o modelo de visão. No terminal: ollama pull {mv}", "erro")
        self.parar_observacao()
        nome = jogos.nome_amigavel(exe)
        self.obs = {"stop": threading.Event(), "exe": exe}
        self._indicador(f"● observando a tela: {nome}", ERRO)
        threading.Thread(target=self._loop_obs, args=(exe, nome, self.obs["stop"]), daemon=True).start()
        self.dizer(f"Observando {nome}. Capturo só quando ele estiver em foco. Se perder FPS, digite 'observar parar'.")

    def parar_observacao(self):
        for s in (self.obs, self.lol):
            if s:
                s["stop"].set()
        self.obs = None
        self._indicador("")

    def _loop_obs(self, exe, nome, stop):
        o, recentes, horas, erros = self.cfg["observacao"], [], [], 0
        while not stop.wait(o["intervalo_s"]):
            if not sistema.processo_rodando(exe):
                break
            j = sistema.janela_ativa()
            if not j or j[0].lower() != exe.lower() or any(w in j[1].lower() for w in o["titulos_nunca_capturar"]):
                continue
            horas = [t for t in horas if time.time() - t < 3600]
            if len(horas) >= o["dicas_max_por_hora"]:
                continue
            try:
                img = cerebro.capturar_tela_b64(o["largura_max"])
                r = cerebro.gerar(self.cfg, cerebro.prompt_observacao(nome, recentes), imagem_b64=img,
                                  max_tokens=120, keep_alive="1m")
                erros = 0
            except Exception as e:
                erros += 1
                log(f"observacao: {e!r}")
                if erros >= 3:
                    self.dizer(f"Parei de observar: {e}", "erro")
                    break
                continue
            if r and not r.upper().startswith("NADA"):
                recentes = (recentes + [r])[-3:]
                horas.append(time.time())
                self.dica(r, nome)
        self.obs = None
        self._indicador("")

    # ================= comandos =================
    def _atalho_natural(self, n):
        """Entende pedidos comuns sem IA (instantâneo e sem erro de classificação)."""
        if not n:
            return None
        if n in ("hora", "horas", "que horas", "que horas sao", "horas agora"):
            return datetime.datetime.now().strftime("São %H:%M.")
        if re.match(r"^(que dia|data|hoje)\b", n) and "noticia" not in n:
            return datetime.datetime.now().strftime("Hoje é %d/%m/%Y.")
        m = re.match(r"^(abra|abre|abrir|inicia|inicie)\s+(o\s+|a\s+)?(.+)$", n)
        if m:
            alvo = m.group(3).strip()
            if alvo not in ("apps", "app", "programas", "programa"):
                return self.cmd_abrir(alvo)
        m = re.match(r"^(pesquise|pesquisa|pesquisar|procure|procura|busque|busca)\s+(por\s+|sobre\s+|o\s+)?(.+)$", n)
        if m:
            termo = m.group(3).strip()
            return self.exigir("pesquisar", f"Pesquisar '{termo}' na web?", lambda: self.cmd_pesquisar(termo))
        m = re.match(r"^(me\s+)?(mostre|mostra|ver|veja|quero ver)\s+(as\s+|os\s+)?noticias?"
                     r"(\s+(sobre|de|do|da)\s+(.+))?$", n)
        if m:
            termo = (m.group(6) or "").strip()
            return self.exigir("pesquisar", "Buscar notícias?", lambda: self.cmd_noticias(termo))
        m = re.match(r"^(me\s+)?(de|da|traz|mostra)\s+(umas?\s+)?dicas?"
                     r"(\s+(de|do|da|sobre)\s+(.+))?$", n)
        if m and (m.group(6) or "").strip():
            return self.cmd_dicas(m.group(6).strip())
        if re.search(r"\b(como|como que)\b.*\b(pc|computador|maquina)\b", n) or \
                re.search(r"\b(esta|ta|tá) (muito )?lento\b", n) or "travando" in n:
            self.dizer("Fazendo diagnóstico completo, só um instante...")
            fg = sistema.janela_ativa()
            rel = sistema.diagnostico_completo(self.cfg, fg[0] if fg else None)
            return sistema.fmt_diagnostico(rel) + f"\n\nRelatório salvo em: {sistema.salvar_relatorio(rel)}"
        if re.search(r"\b(pesando|consumindo|usando)\b", n) and \
                re.search(r"\b(ram|memoria|cpu|processador)\b", n):
            fg = sistema.janela_ativa()
            return "Maiores consumidores de RAM:\n" + sistema.fmt_processos(
                sistema.processos_pesados(self.cfg, fg[0] if fg else None), 12)
        if re.match(r"^limpa(r)?\b", n) and \
                re.search(r"\b(temp|temporario|temporarios|pc|computador|lixo)\b", n):
            return self.cmd_limpar_temp()
        return None

    def _ativar_dono(self):
        """Libera o modo administrador apenas durante esta execução."""
        self.cfg["dono"] = True
        log("modo administrador ativado pela chave")
        return ("Acesso de administrador liberado. Agora eu trato você como Jonatha, o dono.\n"
                "Disponível nesta sessão:\n"
                "• permissões em 'sempre': pesquisar, abrir sites e programas, fechar processos, "
                "limpar temporários e executar comandos do Windows sem pedir confirmação;\n"
                "• painel ADMIN no topo: diagnóstico do PC, otimização de aplicativos opcionais, "
                "troca de provedor/modelo, leitura do código-fonte e engenharia autônoma com "
                "proposta, backup e validação;\n"
                "• ações sensíveis continuam registradas em ~/Sentinel/auditoria.jsonl.\n"
                "Continuam valendo as proteções do Windows/antivírus e os limites do próprio modelo. "
                "Ainda não há acesso remoto a outras máquinas.\n"
                "Para sair do modo dono, digite: dono off.")

    def _desativar_dono(self):
        self.cfg["dono"] = False
        log("modo administrador desativado")
        return "Acesso de administrador encerrado."

    def responder(self, texto, via_ia=False, chave_verificada=None):
        c = self.cfg
        t = texto.strip()
        n = norm(t)
        chave = identidade.e_chave_dono(t) if chave_verificada is None else chave_verificada
        if chave:
            return self._ativar_dono()
        if n in ("dono off", "sair do modo dono", "desativar dono", "modo dono off"):
            return self._desativar_dono()
        cmd, _, arg = t.partition(" ")
        cn, arg = norm(cmd), arg.strip()
        if cn not in CMDS:  # tolera erro de digitação: 'diagnostco' -> 'diagnostico'
            p = difflib.get_close_matches(cn, CMDS, n=1, cutoff=0.78)
            if p:
                cn = p[0]
                n = (cn + ' ' + norm(arg)).strip()
        m2 = difflib.get_close_matches(n, MULTI, n=1, cutoff=0.82)
        if m2:
            n = m2[0]
            cn, arg = n.split()[0], ' '.join(n.split()[1:])

        if cn in ("pesquisa", "pesquisar", "busca", "buscar", "procura", "procurar") and arg:
            return self.exigir("pesquisar", f"Pesquisar '{arg}' na web?", lambda: self.cmd_pesquisar(arg))
        if cn in ("imagem", "imagens", "foto", "fotos") and arg:
            return self.exigir("pesquisar", f"Buscar imagens de '{arg}'?", lambda: self.cmd_imagens(arg))
        if cn in ("noticia", "noticias", "novidade", "novidades"):
            return self.exigir("pesquisar", "Buscar notícias?",
                               lambda: self.cmd_noticias(re.sub(r"^(sobre|de|do|da)\s+", "", arg, flags=re.I)))
        if cn == "ler" and arg:
            return self.cmd_ler(arg, False)
        if cn == "resumir" and arg:
            return self.cmd_ler(arg, True)
        if cn == "abrir" and arg:
            return self.cmd_abrir(arg)
        if cn in ("fechar", "encerrar") and arg:
            return self.cmd_fechar(arg)
        if cn in ("executar", "cmd", "rodar") and arg:
            return self.exigir("executar_comandos", f"Rodar no Windows: {arg}", lambda: self.cmd_exec(arg))
        if cn == "dicas" and arg:
            return self.cmd_dicas(arg)
        if cn == "app" and arg:
            return self.cmd_app(arg)
        if cn == "permissao" or cn == "permissoes":
            return self.cmd_permissao(arg)
        if cn == "bloquear" and arg:
            if arg.lower() not in [b.lower() for b in c["bloqueios"]]:
                c["bloqueios"].append(arg)
                nucleo.salvar_config(c)
            return f"Bloqueado: '{arg}'. Não pesquiso nem abro nada que contenha isso."
        if cn == "liberar" and arg:
            c["bloqueios"] = [b for b in c["bloqueios"] if b.lower() != arg.lower()]
            nucleo.salvar_config(c)
            return f"Liberado: '{arg}'."
        if n == "bloqueios":
            return ("Seus bloqueios:\n" + "\n".join(f"  - {b}" for b in c["bloqueios"])) if c["bloqueios"] \
                else "Nenhum bloqueio: não tenho limites além das permissões. Use 'bloquear <termo>'."
        if cn == "meunome" and arg:
            self.perfil["nome"] = arg[:30]
            nucleo.salvar_perfil(self.perfil)
            return f"Beleza, {arg}!"
        if n in ("registro on", "registro off"):
            self.perfil["consentimento_uso"] = n.endswith("on")
            nucleo.salvar_perfil(self.perfil)
            return "Registro de uso " + ("LIGADO." if n.endswith("on") else "DESLIGADO (também desliga dicas por programa).")
        if n == "esquecer tudo":
            return self.confirmar("Vou apagar seu perfil (uso, buscas, histórico), a memória das conversas e o cache de miniaturas.", self._esquecer)
        if n in ("auditoria", "registro de acoes", "acoes"):
            return self.cmd_auditoria()
        if cn == "observar":
            return self.cmd_observar(arg)
        if cn == "provedor" and arg:
            nome_provedor = norm(arg).replace(" ", "")
            nomes_validos = ("ollama", "openai", "openrouter", "gemini", "deepseek", "groq", "custom")
            if nome_provedor not in nomes_validos:
                return "Provedores: ollama, openai, openrouter, gemini, deepseek, groq ou custom."
            c["ia"]["provedor"] = nome_provedor
            nucleo.salvar_config(c)
            if nome_provedor == "ollama":
                return "Provedor selecionado: Ollama local."
            from ..ai import cloud
            st = cloud.status(c)
            if st["ok"]:
                return f"Provedor selecionado: {nome_provedor} · modelo {st['modelo']}."
            return f"Provedor selecionado: {nome_provedor}. {st.get('motivo', '')}"

        if cn == "modo" and arg:
            modo = norm(arg)
            if modo not in ("normal", "tecnico"):
                return "Use: modo normal ou modo tecnico."
            c["ia"]["modo_resposta"] = modo
            nucleo.salvar_config(c)
            return "Modo de resposta: " + ("técnico (respostas detalhadas)." if modo == "tecnico" else "normal.")
        if cn == "modelo" and len(arg.split()) == 2:
            tipo, nome = arg.split()
            if tipo in ("texto", "visao"):
                c["ia"]["modelo_" + tipo] = nome
                nucleo.salvar_config(c)
                return f"Modelo de {tipo}: {nome}"
        if n in ("ajuda", "help", "?", "comandos"):
            return AJUDA
        if n == "sobre":
            return self.cmd_sobre()
        if n == "ia":
            return self.cmd_ia()
        if n in ("atalho", "atalhos"):
            return sistema.criar_atalhos()
        if n.startswith("autostart") or "iniciar com o windows" in n:
            return sistema.autostart(n.split()[-1] if n.split()[-1] in ("on", "off", "status") else "status")
        if n in ("config", "configuracao"):
            if os.name == "nt":
                subprocess.Popen(["notepad", ARQ_CONFIG])
            return f"Abri o arquivo de regras:\n{ARQ_CONFIG}\nDepois de salvar, digite 'recarregar'."
        if n == "recarregar":
            self.cfg = nucleo.carregar_config()
            return "Regras recarregadas."
        if n in ("hora", "horas", "que horas sao"):
            return datetime.datetime.now().strftime("São %H:%M.")
        if cn in ("clima", "tempo", "previsao", "temperatura"):
            return contexto.falar_clima(c.get("cidade") or "", forcar="agora" in n or "forcar" in n)
        if cn in ("agenda", "compromissos"):
            return contexto.listar()
        if cn == "agendar" and arg:
            return contexto.adicionar(arg)
        if cn in ("desmarcar", "remover") and arg:
            return contexto.remover(arg)
        if cn == "cidade" and arg:
            c["cidade"] = arg.strip()
            nucleo.salvar_config(c)
            return f"Cidade do clima: {arg.strip()}."
        if n in ("meu dia", "meu dia hoje", "resumo do dia", "como esta meu dia",
                 "como ta meu dia", "o que tenho hoje", "o que tem hoje",
                 "o que tem no meu dia", "devo me preocupar com algo",
                 "tenho algo pra me preocupar"):
            return contexto.resumo_dia(c)
        if n in ("data", "que dia e hoje"):
            return datetime.datetime.now().strftime("Hoje é %d/%m/%Y.")
        if n in ("processos", "ram", "memoria"):
            self.dizer("Medindo processos...")
            fg = sistema.janela_ativa()
            return "Maiores consumidores de RAM:\n" + sistema.fmt_processos(
                sistema.processos_pesados(c, fg[0] if fg else None), 12)
        if n in ("erros", "falhas", "logs"):
            self.dizer("Lendo o log do Windows (pode levar alguns segundos)...")
            return "Erros críticos nas últimas 24h:\n" + sistema.fmt_erros(sistema.erros_do_windows())
        if n in ("inicio", "startup", "programas de inicio"):
            it = sistema.programas_de_inicio()
            return ("Iniciam com o Windows:\n" + "\n".join(f"  - {i['nome']}" for i in it)) if it \
                else "Nada encontrado no início do Windows."
        if n == "apps":
            return self.cmd_apps()
        if n in ("limpar temporarios", "limpar temp", "limpeza"):
            return self.cmd_limpar_temp()
        if re.search(r"^(diagnostico|status do (pc|sistema)|como (esta|ta) (o )?(meu )?(pc|computador)|"
                     r"(o )?(pc|computador) (esta|ta) lento|lentidao|travando)$", n):
            self.dizer("Fazendo diagnóstico completo, só um instante...")
            fg = sistema.janela_ativa()
            rel = sistema.diagnostico_completo(c, fg[0] if fg else None)
            return sistema.fmt_diagnostico(rel) + f"\n\nRelatório salvo em: {sistema.salvar_relatorio(rel)}"

        # ---- atalhos naturais: instantâneos, sem passar pela IA ----
        atalho = self._atalho_natural(n)
        if atalho:
            return atalho

        modo = c.get("ia", {}).get("modo_resposta", "normal")
        if n.startswith("resposta tecnica:") or n.startswith("resposta técnica:"):
            modo = "tecnico"
            t = t.split(":", 1)[1].strip()
        if not via_ia and c.get("ia", {}).get("ativa", True) and (c.get("ia", {}).get("provedor") or "ollama") != "ollama":
            from ..ai import cloud
            status_nuvem = cloud.status(c)
            if not status_nuvem.get("ok"):
                return status_nuvem.get("motivo", "Configure a chave de API e reinicie o Sentinel.")
            self.q.put(("stream", ""))
            try:
                resposta = cloud.conversar(c, t, self.perfil["nome"], self._pedaco, historico=self.conversa, lembretes=memoria.buscar(t), modo=modo)
                if resposta:
                    self.conversa = (self.conversa + [{"role": "user", "content": t}, {"role": "assistant", "content": resposta}])[-12:]
                    memoria.registrar(t, resposta)
            except RuntimeError as e:
                return str(e)
            finally:
                self.q.put(("stream_fim", None))
            return ""
        if not via_ia and ia.texto_disponivel(c, cerebro):
            # Resposta em tempo real: os pedaços aparecem conforme o modelo escreve.
            self.q.put(("stream", ""))
            try:
                lembretes = memoria.buscar(t)
                resposta = cerebro.conversar(c, t, self.perfil["nome"], self._pedaco,
                                             max_tokens=1200 if modo == "tecnico" else 300, historico=self.conversa,
                                             lembretes=lembretes, modo=modo)
                if resposta:
                    self.conversa = (self.conversa
                                     + [{"role": "user", "content": t},
                                        {"role": "assistant", "content": resposta}])[-12:]
                    memoria.registrar(t, resposta)
            except RuntimeError as e:
                return str(e)
            finally:
                self.q.put(("stream_fim", None))
            return ""
        if not via_ia and cerebro.status(c)["ok"]:
            modelo = c["ia"]["modelo_texto"]
            return (f"O Ollama está ativo, mas o modelo '{modelo}' não está instalado.\n"
                    f"Instale com: ollama pull {modelo}\n"
                    "Enquanto isso, digite 'ajuda' para ver os comandos disponíveis.")
        return "Ainda não entendi isso. Digite 'ajuda' (ou ligue a IA local: digite 'ia')."

    def _lembrar(self, termo):
        b = self.perfil["buscas"]
        b.append({"q": termo, "t": int(time.time())})
        self.perfil["buscas"] = b[-200:]

    def cmd_pesquisar(self, termo):
        self.dizer(f"Pesquisando: {termo}")
        itens = busca.pesquisar(termo, self.cfg)
        self._lembrar(termo)
        if not itens:
            return "Não achei nada."
        self.resultados = itens
        self.ui(self._mostrar_cartoes, itens)
        return "Clique num resultado pra abrir. 'resumir 2' resume o segundo; 'ler 2' mostra o texto."

    def cmd_imagens(self, termo):
        self.dizer(f"Buscando imagens: {termo}")
        itens = busca.imagens(termo, self.cfg)
        self._lembrar(termo)
        if not itens:
            return "Não achei imagens."
        self.resultados = itens
        self.ui(self._mostrar_grade, itens)
        return "Clique numa imagem pra abrir a página dela."

    def cmd_noticias(self, termo):
        termos = [termo] if termo else self._interesses()
        if not termos:
            return "Sobre o que você quer notícias? Ex.: noticias inteligência artificial"
        todos = []
        for tm in termos[:3]:
            try:
                todos += busca.noticias(tm, self.cfg)[:3]
            except PermissionError:
                pass
        if not todos:
            return "Não achei notícias."
        self.resultados = todos
        self.ui(self._mostrar_cartoes, todos)
        return "Novidades sobre: " + ", ".join(termos[:3])

    def _alvo_url(self, alvo):
        if alvo.isdigit():
            i = int(alvo) - 1
            if not (0 <= i < len(self.resultados)):
                raise PermissionError("Esse número não existe. Faça uma pesquisa primeiro.")
            return self.resultados[i]["url"]
        if not busca.parece_site(alvo):
            raise PermissionError("Use: ler <número do resultado> ou ler <site>.")
        return busca.com_https(alvo)

    def cmd_ler(self, alvo, resumir):
        if nivel(self.cfg, "pesquisar") == "nunca":
            return "Pesquisar está em 'nunca' nas suas permissões."
        url = self._alvo_url(alvo)
        self.dizer("Lendo a página...")
        titulo, texto = busca.texto_da_pagina(url, self.cfg, 6000 if resumir else None)
        if resumir and cerebro.status(self.cfg)["ok"]:
            return f"{titulo}\n\n" + cerebro.resumir(self.cfg, texto)
        return f"{titulo}\n\n{texto[:self.cfg['max_caracteres_pagina']]}" + \
            ("\n\n(Pra resumir de verdade, ligue a IA local: digite 'ia'.)" if resumir else "")

    def cmd_abrir(self, alvo):
        c = self.cfg
        if alvo.isdigit():
            self.abrir_url(self._alvo_url(alvo))
            return None
        prog = {norm(k): v for k, v in c["programas"].items()}
        if busca.parece_site(alvo):
            if busca.bloqueado(alvo, c):
                return "Esse site está nos seus bloqueios."
            return self.exigir("abrir_sites", f"Abrir {alvo}?", lambda: (webbrowser.open(busca.com_https(alvo)), f"Abrindo {alvo}.")[1])

        def abrir():
            try:
                if norm(alvo) in prog:
                    subprocess.Popen(prog[norm(alvo)], shell=True)
                else:
                    os.startfile(alvo)
                return f"Abrindo {alvo}."
            except Exception:
                return f"Não achei '{alvo}'. Você pode cadastrar em 'programas' no config ('config')."
        return self.exigir("abrir_programas", f"Abrir {alvo}?", abrir)

    def cmd_fechar(self, alvo):
        prot = {x.lower() for x in self.cfg["protegidos"]}
        try:
            if alvo.isdigit():
                p = psutil.Process(int(alvo))
            else:
                alvo_n = norm(alvo)
                procs = list(psutil.process_iter(["name"]))
                exatos = [x for x in procs if norm(x.info["name"] or "") == alvo_n]
                cand = exatos or [x for x in procs if norm(x.info["name"] or "").startswith(alvo_n)]
                if not cand:
                    raise StopIteration
                if len(cand) > 1 and not exatos:
                    nomes = ", ".join(sorted({x.info["name"] for x in cand}))
                    return (f"Mais de um processo combina com '{alvo}': {nomes}.\n"
                            "Use o PID (ex.: fechar 1234) ou o nome exato.")
                p = cand[0]
            nome = p.name()
        except (psutil.Error, StopIteration):
            return "Não achei esse processo."
        if nome.lower() in prot or p.pid == os.getpid():
            return f"{nome} está na lista de protegidos. Não vou mexer."

        def fazer():
            try:
                p.terminate()
                p.wait(5)
                return f"{nome} encerrado."
            except Exception as e:
                return f"Não consegui encerrar: {e}"
        return self.exigir("fechar_processos", f"Encerrar {nome} (PID {p.pid})? Dados não salvos podem se perder.", fazer)

    def cmd_exec(self, cmd):
        try:
            cod, saida = sistema.executar_comando(cmd)
        except subprocess.TimeoutExpired:
            return "O comando passou de 60s e foi interrompido."
        return f"(código {cod})\n{saida or '(sem saída)'}"

    def cmd_limpar_temp(self):
        qtd, total, _ = sistema.limpar_temporarios(False)
        if not qtd:
            return "Nada pra limpar: sem arquivos temporários com mais de 1 dia."

        def fazer():
            q2, t2, f2 = sistema.limpar_temporarios(True)
            return f"Apaguei {q2} arquivos e liberei ~{t2 / 1048576:.0f} MB ({f2} em uso foram pulados)."
        return self.exigir("limpar_temporarios", f"Posso apagar {qtd} arquivos temporários (~{total / 1048576:.0f} MB) com mais de 1 dia?", fazer)

    def cmd_apps(self):
        top = sorted(self.perfil["uso"].items(), key=lambda x: -x[1])[:10]
        if not top:
            return "Ainda não tenho dados de uso" + ("" if self.perfil["consentimento_uso"] else " (registro desligado: 'registro on')") + "."
        L = ["Programas que você mais usa:"]
        for exe, s in top:
            aj = self.pref(exe).get("ajuda", "perguntar")
            L.append(f"  {jogos.nome_amigavel(exe)} ({exe}): {fmt_tempo(s)} · dicas: {aj}")
        return "\n".join(L) + "\n\nMude com: app <exe> sempre|perguntar|nunca"

    def cmd_app(self, arg):
        p = arg.split()
        if len(p) == 2 and p[1].lower() in NIVEIS:
            self.pref(p[0])["ajuda"] = p[1].lower()
            nucleo.salvar_perfil(self.perfil)
            return f"{p[0]}: dicas em '{p[1].lower()}'."
        if len(p) == 3 and p[1].lower() == "observar" and p[2].lower() in ("nunca", "perguntar"):
            self.pref(p[0])["observar"] = p[2].lower()
            nucleo.salvar_perfil(self.perfil)
            return f"{p[0]}: observação em '{p[2].lower()}'."
        return "Use: app <exe> sempre|perguntar|nunca   ou   app <exe> observar nunca|perguntar"

    def cmd_dicas(self, app):
        exe = app if app.lower().endswith(".exe") else app.lower() + ".exe"
        nome = jogos.nome_amigavel(exe)
        lista = jogos.DICAS_APP.get(exe.lower(), []) + jogos.DICAS_CAT.get((jogos.CONHECIDOS.get(exe.lower()) or {}).get("cat"), [])
        if lista:
            return f"Dicas de {nome}:\n" + "\n".join(f"  - {d}" for d in lista)
        if cerebro.status(self.cfg)["ok"]:
            return f"Dicas de {nome} (gerado pela IA local, confira):\n" + cerebro.dicas_do_app(self.cfg, nome)
        return self.exigir("pesquisar", f"Não tenho dicas guardadas de {nome}. Pesquisar na web?",
                           lambda: self.cmd_pesquisar(f"{nome} dicas e atalhos"))

    def cmd_auditoria(self):
        regs = audit.ler(limite=20)
        if not regs:
            return "Ainda não há ações registradas."
        L = ["Últimas ações registradas:"]
        for r in regs:
            alvo = r.get("texto") or r.get("detalhe") or r.get("ferramenta") or ""
            L.append(f"  {r['ts']} · {r['acao']} · {str(alvo)[:70]} · {r['resultado']}")
        return "\n".join(L)

    def cmd_permissao(self, arg):
        c = self.cfg
        p = arg.split()
        if len(p) == 2 and p[0] in PERMISSOES_DESC and p[1].lower() in NIVEIS:
            c["permissoes"][p[0]] = p[1].lower()
            nucleo.salvar_config(c)
            return f"Ok: {p[0]} = {p[1].lower()}."
        L = ["Suas permissões (sempre = faço direto | perguntar = peço seu OK | nunca = bloqueado):"]
        L += [f"  {f.permissao}: {nivel(c, f.permissao)}  — {f.descricao}"
              for f in ferramentas.listar() if f.permissao]
        L.append("\nMude com: permissao <acao> <sempre|perguntar|nunca>   (ex.: permissao pesquisar perguntar)")
        L.append("Observar a tela SEMPRE pergunta antes, toda vez.")
        return "\n".join(L)

    def cmd_observar(self, arg):
        if norm(arg) in ("parar", "stop", "fim"):
            self.parar_observacao()
            return "Parei de observar e de acompanhar."

        def comecar():
            def go():
                time.sleep(6)
                j = sistema.janela_ativa()
                if not j or j[0].lower() in jogos.IGNORAR_EXE:
                    return self.dizer("Não vi nenhum programa em foco. Tente de novo.", "erro")
                self.iniciar_observacao(j[0])
            threading.Thread(target=go, daemon=True).start()
            return "Troque agora pra janela que quer observar. Começo em 6 segundos."
        return self.confirmar("Vou observar a tela do programa que estiver em foco. As capturas ficam só na memória.", comecar)

    def _esquecer(self):
        self.perfil.clear()
        self.perfil.update(nucleo._mesclar(nucleo.PERFIL_PADRAO, {}))
        nucleo.salvar_perfil(self.perfil)
        memoria.limpar()
        self.conversa.clear()
        if os.path.isdir(PASTA_CACHE):
            for a in os.listdir(PASTA_CACHE):
                try:
                    os.remove(os.path.join(PASTA_CACHE, a))
                except OSError:
                    pass
        return "Pronto: perfil, memória das conversas e cache apagados. Seu nome e consentimentos também; vou perguntar de novo na próxima vez."

    def cmd_ia(self):
        c = self.cfg
        selecionado = (c.get("ia", {}).get("provedor") or "ollama").lower()
        if selecionado != "ollama":
            from ..ai import cloud
            st = cloud.status(c)
            if not st.get("ok"):
                return "Provedor: " + selecionado.upper() + " · INDISPONÍVEL\\n" + st.get("motivo", "Configuração incompleta")
            return ("Provedor: " + selecionado.upper() + " · ATIVO\\nModelo: " + st["modelo"] +
                    "\\nChave: variável de ambiente " + st["chave_env"] +
                    "\\nModo de resposta: " + c["ia"].get("modo_resposta", "normal"))
        st = cerebro.status(c, True)
        if not st["ok"]:
            return ("Ollama: DESLIGADO (" + st.get("motivo", "") + ").\\nPra ligar (opcional, tudo offline):\\n"
                    "  1) Instale o Ollama: ollama.com\\n"
                    "  2) No terminal: ollama pull " + c["ia"]["modelo_texto"] + " (conversa/resumos)\\n"
                    "  3) No terminal: ollama pull " + c["ia"]["modelo_visao"] + " (observar tela)")
        return ("Ollama: ATIVO. Modelos instalados: " + (", ".join(st["modelos"]) or "nenhum") + ".\\n"
                "Texto: " + c["ia"]["modelo_texto"] + (" OK" if cerebro.tem_modelo(c, c["ia"]["modelo_texto"]) else " (não instalado)") + "\\n"
                "Visão: " + c["ia"]["modelo_visao"] + (" OK" if cerebro.tem_modelo(c, c["ia"]["modelo_visao"]) else " (não instalado)") + "\\n"
                "Modo de resposta: " + c["ia"].get("modo_resposta", "normal"))
    def cmd_sobre(self):
        return (f"ONDE RODO: neste PC, como programa comum. Sem servidor, conta ou nuvem.\n"
                f"DADOS: {PASTA}\n  config.json (suas regras), perfil.json (nome, uso por programa, buscas), "
                "relatorios, cache de miniaturas, sentinel.log.\n"
                "SAI DO PC: só as pesquisas (DuckDuckGo) e as páginas/imagens que você pede. Sem telemetria.\n"
                f"QUEM TEM ACESSO: ninguém pela internet (só abro a porta local 127.0.0.1:{PORTA_INSTANCIA}). "
                "Quem usar seu usuário do Windows pode abrir o programa e ler a pasta. Capturas de tela nunca vão pra disco.\n"
                "IA: nenhuma embutida. Opcional: modelo open source local via Ollama (digite 'ia').")

    def rodar(self):
        self.root.mainloop()


def main():
    a = sys.argv[1:]
    if "--gerar-icone" in a:
        return print(sistema.gerar_icone())
    if "--instalar" in a:
        return print(sistema.autostart("on"))
    if "--remover" in a:
        return print(sistema.autostart("off"))
    if "--atalho" in a:
        return print(sistema.criar_atalhos())
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    cfg, perfil = nucleo.carregar_config(), nucleo.carregar_perfil()
    sock = sistema.instancia_unica()
    if sock is None:
        return
    try:
        App(cfg, perfil, "--minimizado" in a, sock).rodar()
    except Exception as e:
        log(f"falha fatal: {e!r}")
        raise


if __name__ == "__main__":
    main()
