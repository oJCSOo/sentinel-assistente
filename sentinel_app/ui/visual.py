# -*- coding: utf-8 -*-
"""
SENTINEL - camada visual (dashboard translucido)

Visual de referencia: fundo crepuscular, cards de vidro arredondados, orbe
central animado e painel de metricas. Tudo que tem curva e desenhado com PIL
e reduzido (supersampling) para nao ficar serrilhado; o Tkinter so exibe.
A logica de comandos continua em app.py.
"""
import datetime
import math
import os
import time
import tkinter as tk
from tkinter import font as tkfont

import psutil

# ---------------------------------------------------------------- paleta
TXT = "#eaf7ff"
MUTED = "#93a9bd"
CIANO = "#45e2ff"
VIOLETA = "#7f9dff"
ROSA = "#8fd8ff"
OK = "#5cf2b6"
ALERTA = "#ffcf7a"
ERRO = "#ff8fa3"
BG = "#04080f"

VIDRO = "#0a1622"
VIDRO_BORDA = "#2c6f8f"
PILL = "#0b1a28"
PILL_BORDA = "#2f7f9e"


def _rgb(cor):
    return (int(cor[1:3], 16), int(cor[3:5], 16), int(cor[5:7], 16))


def _hex(r, g, b):
    return "#%02x%02x%02x" % (max(0, min(255, int(r))),
                              max(0, min(255, int(g))),
                              max(0, min(255, int(b))))


# ---------------------------------------------------------------- fundo
_PARADAS = [
    (0.00, (3, 6, 13)),
    (0.30, (5, 10, 22)),
    (0.55, (7, 16, 32)),
    (0.74, (9, 24, 44)),
    (0.86, (8, 20, 40)),
    (1.00, (3, 7, 16)),
]


def _cor_vertical(t):
    for i in range(len(_PARADAS) - 1):
        t0, c0 = _PARADAS[i]
        t1, c1 = _PARADAS[i + 1]
        if t0 <= t <= t1:
            f = (t - t0) / max(1e-6, t1 - t0)
            return tuple(c0[k] + (c1[k] - c0[k]) * f for k in range(3))
    return _PARADAS[-1][1]


def _logo_png(tam=96):
    from PIL import Image, ImageDraw
    s = 4
    im = Image.new("RGBA", (tam * s, tam * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = tam * s / 2
    topo = 10 * s
    base = 54 * s
    larg = 26 * s
    d.polygon([(cx, topo), (cx + larg, base), (cx - larg, base)],
              outline=_rgb(CIANO) + (255,), width=3 * s)
    d.line([(cx - 13 * s, 62 * s), (cx + 13 * s, 62 * s)],
           fill=_rgb(VIOLETA) + (255,), width=3 * s)
    d.line([(cx - 6 * s, 74 * s), (cx + 6 * s, 74 * s)],
           fill=_rgb(ROSA) + (255,), width=3 * s)
    return im.resize((tam, tam), Image.LANCZOS)


def _gerar_fundo(w, h):
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        c = _cor_vertical(y / max(1, h - 1))
        d.line([(0, y), (w, y)], fill=tuple(int(v) for v in c))

    # brilho azul do horizonte
    glow = Image.new("RGB", (w, h), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = int(w * 0.54), int(h * 0.94)
    for i in range(30, 0, -1):
        rw = int(w * 0.05 * i)
        rh = int(rw * 0.30)
        gd.ellipse([cx - rw, cy - rh, cx + rw, cy + rh],
                   fill=(4, 16, 34) if i < 16 else (3, 10, 22))
    glow = glow.filter(ImageFilter.GaussianBlur(38))
    img = ImageChops.add(img, glow)

    # montanhas (borda suavizada pelo blur)
    sil = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sil)
    sd.polygon([(0, h), (0, h * .93), (w * .18, h * .84), (w * .36, h * .95),
                (w * .55, h * .86), (w * .74, h * .97), (w, h * .88), (w, h)],
               fill=(10, 20, 38, 235))
    sd.polygon([(0, h), (0, h * .97), (w * .22, h * .90), (w * .45, h * .99),
                (w * .68, h * .91), (w, h * .98), (w, h)],
               fill=(6, 12, 24, 245))
    sil = sil.filter(ImageFilter.GaussianBlur(2))
    img = Image.alpha_composite(img.convert("RGBA"), sil).convert("RGB")

    # logo e cantos (tambem suavizados)
    logo = _logo_png(92)
    img.paste(logo, (52, 8), logo)
    d = ImageDraw.Draw(img)
    d.line([(28, 86), (28, 44), (70, 44)], fill=_rgb("#3e7b96"), width=1)
    d.line([(28, h - 44), (28, h - 26), (50, h - 26)], fill=_rgb("#3e7b96"), width=1)
    d.line([(w - 28, h - 26), (w - 10, h - 26)], fill=_rgb("#3e7b96"), width=1)
    return img


def _pinta_fundo(app):
    cv = app.fundo
    w = max(320, cv.winfo_width())
    h = max(240, cv.winfo_height())
    if (w, h) == app._bg_size:
        return
    app._bg_size = (w, h)
    try:
        from PIL import ImageTk
        img = _gerar_fundo(w, h)
        app._bg_img = img
        app._bg_photo = ImageTk.PhotoImage(img)
        cv.delete("fundo_img")
        cv.create_image(0, 0, image=app._bg_photo, anchor="nw", tags="fundo_img")
        cv.tag_lower("fundo_img")
        _layout(app, w, h)
    except Exception as e:
        app._bg_img = None
        try:
            app.dizer(f"visual: {e!r}", "erro")
        except Exception:
            pass


# ---------------------------------------------------------------- imagens
def _img_card(app, x, y, w, h, raio=22, fill=VIDRO, borda=VIDRO_BORDA):
    """Card arredondado ja composto sobre o fundo (cantos suaves)."""
    from PIL import Image, ImageDraw
    base = getattr(app, "_bg_img", None)
    w, h = int(w), int(h)
    if base is None or w < 12 or h < 12:
        return None
    x0, y0 = int(x), int(y)
    fundo = base.crop((x0, y0, x0 + w, y0 + h)).convert("RGBA")
    s = 3
    over = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius=raio * s,
                        fill=_rgb(fill) + (250,),
                        outline=_rgb(borda) + (200,), width=max(1, s))
    over = over.resize((w, h), Image.LANCZOS)
    return Image.alpha_composite(fundo, over).convert("RGB")


def _img_orbe(raio):
    from PIL import Image, ImageDraw
    s = 3
    d = (raio + 66) * 2
    im = Image.new("RGBA", (d * s, d * s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    c = d * s // 2
    for i in range(16, 0, -1):
        r = (raio + i * 4) * s
        dr.ellipse([c - r, c - r, c + r, c + r],
                   outline=(40, 150, 210, max(0, 18 - i)), width=s * 2)
    segs = 180
    for i in range(segs):
        a0 = i * (360 / segs)
        a1 = a0 + (360 / segs) + 0.8
        cor = _mistura_arco(i / segs)
        r = raio * s
        dr.arc([c - r, c - r, c + r, c + r], a0, a1,
               fill=_rgb(cor) + (255,), width=5 * s)
    r2 = (raio - 18) * s
    dr.ellipse([c - r2, c - r2, c + r2, c + r2],
               outline=_rgb("#1e5875") + (170,), width=s)
    return im.resize((d, d), Image.LANCZOS)


def _img_circulo(diam, fill, borda):
    from PIL import Image, ImageDraw
    s = 4
    im = Image.new("RGBA", (diam * s, diam * s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.ellipse([1, 1, diam * s - 2, diam * s - 2],
               fill=_rgb(fill) + (255,), outline=_rgb(borda) + (255,), width=s)
    return im.resize((diam, diam), Image.LANCZOS)


def _mistura_arco(f):
    if f < 0.5:
        a, b = "#1f7bff", CIANO
        f = f / 0.5
    else:
        a, b = CIANO, "#d4fbff"
        f = (f - 0.5) / 0.5
    ca, cb = _rgb(a), _rgb(b)
    return _hex(ca[0] + (cb[0] - ca[0]) * f,
                ca[1] + (cb[1] - ca[1]) * f,
                ca[2] + (cb[2] - ca[2]) * f)


def _set_bar(medidor, pct):
    cv, ret = medidor
    w = cv.winfo_width()
    if w < 4:
        return
    pct = max(0.0, min(100.0, float(pct)))
    cv.coords(ret, 0, 0, max(3, w * pct / 100.0), 6)


# ---------------------------------------------------------------- cartao
class Cartao:
    def __init__(self, app, pai, raio=22, pad=20):
        self.app = app
        self.raio = raio
        self.pad = pad
        self.cv = tk.Canvas(pai, highlightthickness=0, bd=0, bg=BG)
        self.corpo = tk.Frame(self.cv, bg=VIDRO)
        self.janela = self.cv.create_window(pad, pad, window=self.corpo, anchor="nw")
        self.cor = VIDRO
        self._foto = None

    def geometria(self, x, y, w, h):
        self.cv.place(x=x, y=y, width=w, height=h)
        self.cv.delete("card")
        img = _img_card(self.app, x, y, w, h, self.raio)
        if img is not None:
            from PIL import ImageTk
            self._foto = ImageTk.PhotoImage(img)
            self.cv.create_image(0, 0, image=self._foto, anchor="nw", tags="card")
        self.cv.coords(self.janela, self.pad, self.pad)
        self.cv.itemconfig(self.janela,
                           width=max(10, int(w) - 2 * self.pad),
                           height=max(10, int(h) - 2 * self.pad))
        self.corpo.configure(bg=VIDRO)
        self.cv.tag_lower("card")


# ---------------------------------------------------------------- montagem
def montar(app):
    app._vis = {}
    raiz = tk.Frame(app.root, bg=BG)
    raiz.pack(fill="both", expand=True)
    app._raiz_visual = raiz

    fundo = tk.Canvas(raiz, bg=BG, highlightthickness=0, bd=0)
    fundo.place(x=0, y=0, relwidth=1, relheight=1)
    app.fundo = fundo
    app._bg_photo = None
    app._bg_img = None
    app._bg_size = (0, 0)
    fundo.bind("<Configure>", lambda e: _pinta_fundo(app))

    v = app._vis
    v["sis"] = Cartao(app, raiz, raio=24, pad=22)
    v["atl"] = Cartao(app, raiz, raio=24, pad=20)
    v["con"] = Cartao(app, raiz, raio=26, pad=24)

    _montar_sistema(app, v["sis"].corpo)
    _montar_atalhos(app, v["atl"].corpo)
    _montar_conversa(app, v["con"].corpo)
    _montar_entrada(app, raiz)
    _iniciar_orbe(app)
    _atualizar_relogio(app)
    app.root.after(120, lambda: _pinta_fundo(app))


def _montar_sistema(app, pai):
    v = app._vis
    cor = VIDRO
    tk.Label(pai, text="Sistema", fg=TXT, bg=cor,
             font=("Segoe UI", 12)).pack(anchor="w", pady=(0, 14))

    def linha(rotulo, icone):
        f = tk.Frame(pai, bg=cor)
        f.pack(fill="x", pady=9)
        tk.Label(f, text=icone, fg=MUTED, bg=cor, font=("Segoe UI", 12),
                 width=2, anchor="w").pack(side="left")
        tk.Label(f, text=rotulo, fg=MUTED, bg=cor, font=("Segoe UI", 10),
                 anchor="w").pack(side="left")
        valor = tk.Label(f, text="--%", fg=TXT, bg=cor, width=5, anchor="e",
                         font=("Segoe UI", 12, "bold"))
        valor.pack(side="right")
        cv = tk.Canvas(f, height=8, bg="#414a80", highlightthickness=0)
        cv.pack(side="left", fill="x", expand=True, padx=(12, 14))
        ret = cv.create_rectangle(0, 0, 0, 8, fill=VIOLETA, outline="")
        return (cv, ret), valor

    v["bar_cpu"], v["val_cpu"] = linha("CPU", "▤")
    v["bar_ram"], v["val_ram"] = linha("RAM", "▥")
    v["bar_dsk"], v["val_dsk"] = linha("Armazenamento", "▣")

    v["status"] = tk.Label(pai, text="local · online", fg=OK, bg=cor,
                           font=("Segoe UI", 9))
    v["status"].pack(anchor="w", pady=(12, 0))


def _montar_atalhos(app, pai):
    v = app._vis
    cor = VIDRO
    tk.Label(pai, text="⚡  Atalhos", fg=TXT, bg=cor,
             font=("Segoe UI", 12)).pack(anchor="w", pady=(0, 10))
    grade = tk.Frame(pai, bg=cor)
    grade.pack(fill="x", expand=True)
    itens = (("⌂", "Diagnóstico", "diagnostico"),
             ("⌕", "Pesquisar", "pesquisar "),
             ("⚙", "Permissões", "permissao"),
             ("▥", "Estatísticas", "processos"))
    v["_cirs"] = []
    for i, (ico, rot, cmd) in enumerate(itens):
        col = tk.Frame(grade, bg=cor, cursor="hand2")
        col.grid(row=0, column=i, padx=2, pady=4)
        grade.columnconfigure(i, weight=1, uniform="at")
        circ = tk.Canvas(col, width=50, height=50, bg=cor,
                         highlightthickness=0, cursor="hand2")
        circ.pack()
        foto = None
        try:
            from PIL import ImageTk
            foto = ImageTk.PhotoImage(_img_circulo(50, "#454f86", VIDRO_BORDA))
            circ.create_image(25, 25, image=foto)
        except Exception:
            circ.create_oval(3, 3, 47, 47, outline=VIDRO_BORDA, width=1)
        texto = circ.create_text(25, 25, text=ico, fill=TXT,
                                 font=("Segoe UI", 15))
        nome = tk.Label(col, text=rot, fg=MUTED, bg=cor, font=("Segoe UI", 8),
                        cursor="hand2", wraplength=88, justify="center")
        nome.pack(pady=(6, 0))
        v["_cirs"].append(foto)

        def clicar(_=None, c=cmd):
            app.rodar_comando(c)

        for wdg in (col, circ, nome):
            wdg.bind("<Button-1>", clicar)
        circ.bind("<Enter>", lambda e, c=circ, it=texto: c.itemconfig(it, fill=CIANO))
        circ.bind("<Leave>", lambda e, c=circ, it=texto: c.itemconfig(it, fill=TXT))


def _montar_conversa(app, pai):
    v = app._vis
    cor = VIDRO
    nome = (app.perfil.get("nome") or "Jhon").strip() or "Jhon"

    tk.Label(pai, text="✧  Sentinel", fg=TXT, bg=cor,
             font=("Segoe UI", 12)).pack(anchor="w")
    saud = tk.Frame(pai, bg=cor)
    saud.pack(anchor="w", pady=(14, 2))
    tk.Label(saud, text="Olá, ", fg=TXT, bg=cor,
             font=("Segoe UI", 18)).pack(side="left")
    tk.Label(saud, text=nome + ".", fg=VIOLETA, bg=cor,
             font=("Segoe UI", 18, "bold")).pack(side="left")
    tk.Label(pai, text="Como posso ajudar?", fg=TXT, bg=cor,
             font=("Segoe UI", 15)).pack(anchor="w", pady=(0, 12))
    tk.Frame(pai, bg="#4a5490", height=1).pack(fill="x", pady=(0, 10))

    corpo = tk.Frame(pai, bg=cor)
    corpo.pack(fill="both", expand=True)
    app.rol = tk.Canvas(corpo, width=8, bg=cor, highlightthickness=0, cursor="arrow")
    app.rol.pack(side="right", fill="y", padx=(0, 2))
    app._rol_first, app._rol_last = 0.0, 1.0
    app.rol_thumb = app.rol.create_rectangle(2, 8, 6, 40, fill="#6d7bb5", outline="")
    app.chat = tk.Text(corpo, wrap="word", state="disabled", bg=cor, fg=TXT, bd=0,
                       padx=2, pady=6, font=("Segoe UI", 11), relief="flat",
                       yscrollcommand=app._rolagem, cursor="arrow",
                       insertbackground=CIANO, selectbackground="#46518c",
                       spacing1=3, spacing3=5)
    app.chat.pack(side="left", fill="both", expand=True)
    app.rol.bind("<Configure>", lambda e: app._desenhar_rolagem())
    app.rol.bind("<Button-1>", app._rol_clique)
    app.rol.bind("<B1-Motion>", app._rol_arrasto)

    app.chat.tag_config("meta", foreground=MUTED, background=cor,
                        font=("Consolas", 8, "bold"), spacing1=5)
    app.chat.tag_config("usuario", foreground="#ffffff", background="#5d6aa6",
                        justify="right", lmargin1=40, lmargin2=40,
                        spacing1=5, spacing3=8)
    app.chat.tag_config("sentinel", foreground=TXT, background="#414a80",
                        lmargin1=0, lmargin2=0, rmargin=8, spacing1=3, spacing3=8)
    app.chat.tag_config("alerta", foreground=ALERTA, background="#56462f",
                        lmargin1=0, lmargin2=0, spacing1=3, spacing3=8)
    app.chat.tag_config("erro", foreground=ERRO, background="#56313c",
                        lmargin1=0, lmargin2=0, spacing1=3, spacing3=8)

    v["lbl_obs"] = tk.Label(pai, text="", fg=ERRO, bg=cor,
                            font=("Segoe UI", 9, "bold"))
    v["lbl_obs"].pack(anchor="w", pady=(8, 0))


def _montar_entrada(app, raiz):
    v = app._vis
    pill = tk.Canvas(raiz, height=58, highlightthickness=0, bd=0, bg=BG)
    v["pill"] = pill
    v["pill_foto"] = None

    caixa = tk.Frame(pill, bg=PILL)
    app.caixa = caixa
    app.entrada = tk.Entry(caixa, bg=PILL, fg=MUTED, insertbackground=CIANO,
                           bd=0, font=("Segoe UI", 13), relief="flat")
    app.entrada.pack(side="left", fill="x", expand=True, ipady=12, padx=(22, 8))
    app.botao_enviar = tk.Button(
        caixa, text="➤", command=app.enviar, bg="#4b5590", fg="#ffffff", bd=0,
        font=("Segoe UI", 12, "bold"), padx=16, pady=7, cursor="hand2",
        activebackground=VIOLETA, activeforeground="#1a1a2e")
    app.botao_enviar.pack(side="right", padx=7, pady=7)

    v["pill_janela"] = pill.create_window(0, 0, window=caixa, anchor="nw")
    app.entrada.bind("<Return>", lambda e: app.enviar())
    app.entrada.bind("<Up>", lambda e: app._hist(-1))
    app.entrada.bind("<Down>", lambda e: app._hist(1))

    app._ph_ativo = True
    app.entrada.insert(0, "Fale comigo...")
    app.entrada.bind("<FocusIn>", app._ph_entrar)
    app.entrada.bind("<FocusOut>", app._ph_sair)
    app.entrada.bind("<KeyPress>", app._ph_digitar)
    app.entrada.focus_set()


def _pintar_pill(app, x, y, w, h):
    v = app._vis
    pill = v["pill"]
    pill.place(x=x, y=y, width=w, height=h)
    img = _img_card(app, x, y, w, h, raio=h // 2, fill=PILL, borda=PILL_BORDA)
    if img is not None:
        try:
            from PIL import ImageTk
            v["pill_foto"] = ImageTk.PhotoImage(img)
            pill.delete("pill")
            pill.create_image(0, 0, image=v["pill_foto"], anchor="nw", tags="pill")
            pill.tag_lower("pill")
        except Exception:
            pass
    pill.coords(v["pill_janela"], 3, 3)
    pill.itemconfig(v["pill_janela"], width=w - 6, height=h - 6)


# ---------------------------------------------------------------- layout
def _layout(app, w, h):
    v = getattr(app, "_vis", None)
    if not v:
        return

    topo = 108
    m = 34
    larg_esq = int(min(430, max(320, w * 0.235)))
    larg_dir = int(min(470, max(330, w * 0.265)))

    x_esq = m
    y_sis = topo + 24
    h_sis = int(min(268, max(220, h * 0.28)))
    y_atl = y_sis + h_sis + 18
    h_atl = max(150, h - y_atl - 132)

    x_dir = w - m - larg_dir
    y_dir = topo + 24
    h_dir = max(320, h - y_dir - 132)

    v["sis"].geometria(x_esq, y_sis, larg_esq, h_sis)
    v["atl"].geometria(x_esq, y_atl, larg_esq, h_atl)
    v["con"].geometria(x_dir, y_dir, larg_dir, h_dir)

    px1 = x_esq + larg_esq + 40
    px2 = x_dir - 26
    if px2 - px1 < 280:
        px1, px2 = x_esq + 20, x_dir - 20
    larg_pill = max(260, px2 - px1)
    _pintar_pill(app, px1, h - 100, larg_pill, 58)

    cy = int((y_sis + (h - 130)) / 2)
    cx = int((px1 + px2) / 2)
    raio = int(min(190, max(110, (min(w, h) * 0.16))))
    _desenhar_orbe(app, cx, cy, raio)
    _desenhar_chrome(app, w, h)


def _desenhar_chrome(app, w, h):
    cv = app.fundo
    cv.delete("chrome")
    t = "chrome"

    cv.create_line(126, 26, 126, 78, fill="#3e7b96", width=1, tags=t)
    cv.create_text(142, 40, text="S E N T I N E L", anchor="w",
                   fill=TXT, font=("Segoe UI", 15, "bold"), tags=t)
    cv.create_text(142, 64, text="I A   A S S I S T E N T E   P E S S O A L",
                   anchor="w", fill=MUTED, font=("Segoe UI", 8), tags=t)

    # direita: ONLINE | data | hora (posicoes medidas, nunca encostam)
    agora = datetime.datetime.now()
    dias = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
    texto_hora = agora.strftime("%H:%M")
    texto_data = f"{dias[agora.weekday()]}, {agora.day:02d} {agora.strftime('%b')} {agora.year}"

    f_hora = tkfont.Font(family="Segoe UI", size=21)
    f_data = tkfont.Font(family="Segoe UI", size=11)
    f_on = tkfont.Font(family="Segoe UI", size=10, weight="bold")
    w_hora = f_hora.measure("00:00")
    w_data = f_data.measure("Seg, 00 Dez 0000")
    w_on = f_on.measure("ONLINE")

    y = 52
    folga = 20

    x_dir = w - 44
    cv.create_text(x_dir, y, text=texto_hora, anchor="e", fill=TXT,
                   font=f_hora, tags=("hora", "chrome"))
    x_sep1 = x_dir - w_hora - folga
    cv.create_line(x_sep1, 38, x_sep1, 66, fill="#7d87b3", width=1, tags=t)

    x_data = x_sep1 - folga
    cv.create_text(x_data, y, text=texto_data, anchor="e", fill=TXT,
                   font=f_data, tags=("data", "chrome"))
    x_sep2 = x_data - w_data - folga
    cv.create_line(x_sep2, 38, x_sep2, 66, fill="#7d87b3", width=1, tags=t)

    x_on = x_sep2 - folga
    cv.create_text(x_on, y, text="ONLINE", anchor="e", fill=OK,
                   font=f_on, tags=t)
    cv.create_oval(x_on + 6, y - 5, x_on + 14, y + 3, fill=OK, outline="", tags=t)

    for i in range(4):
        x = w - 128 + i * 20
        cor = CIANO if i == 0 else "#7d87b3"
        cv.create_oval(x, h - 36, x + 8, h - 28, fill=cor, outline="", tags=t)


def _desenhar_orbe(app, cx, cy, raio):
    cv = app.fundo
    cv.delete("orbe")
    cv.delete("orbe_bar")
    cv.delete("orbe_texto")
    try:
        from PIL import ImageTk
        foto = ImageTk.PhotoImage(_img_orbe(raio))
        app._orbe_foto = foto
        app._orbe_pos = (cx - raio - 66, cy - raio - 66)
        cv.create_image(*app._orbe_pos, image=foto, anchor="nw", tags="orbe")
    except Exception:
        app._orbe_pos = None

    app._orbe_barras = []
    app._orbe_centro = (cx, cy)
    n = 7
    passo = 11
    cores = (VIOLETA, CIANO, CIANO, CIANO, CIANO, CIANO, VIOLETA)
    for i in range(n):
        x = cx - (n - 1) * passo / 2 + i * passo
        alt = 40 if i == 3 else 14
        item = cv.create_line(x - 2, cy - alt / 2, x + 2, cy + alt / 2,
                              fill=cores[i], width=4, capstyle="round",
                              tags="orbe_bar")
        app._orbe_barras.append(item)
    cv.tag_raise("orbe_bar")

    cv.create_text(cx, cy + raio + 44, text="P R O N T O", fill=CIANO,
                   font=("Consolas", 10, "bold"), tags="orbe_texto")
    cv.create_text(cx, cy + raio + 68, text="Pergunte ou digite um comando.",
                   fill=MUTED, font=("Segoe UI", 9), tags="orbe_texto")


def _iniciar_orbe(app):
    cv = app.fundo
    cores = (VIOLETA, CIANO, CIANO, CIANO, CIANO, CIANO, VIOLETA)

    def passo():
        if not cv.winfo_exists():
            return
        centro = getattr(app, "_orbe_centro", None)
        barras = getattr(app, "_orbe_barras", [])
        if centro and barras:
            t = time.time()
            cx, cy = centro
            n = len(barras)
            passo_x = 11
            for i, item in enumerate(barras):
                alt = 12 + abs(math.sin(t * 2.4 + i * 0.7)) * 44
                x = cx - (n - 1) * passo_x / 2 + i * passo_x
                cv.coords(item, x - 2, cy - alt / 2, x + 2, cy + alt / 2)
                cv.itemconfig(item, fill=cores[i % len(cores)])
        app.root.after(70, passo)

    app.root.after(300, passo)


def _atualizar_relogio(app):
    cv = app.fundo
    dias = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]

    def passo():
        if not cv.winfo_exists():
            return
        agora = datetime.datetime.now()
        try:
            cv.itemconfig("hora", text=agora.strftime("%H:%M"))
            cv.itemconfig("data",
                          text=f"{dias[agora.weekday()]}, {agora.day:02d} "
                               f"{agora.strftime('%b')} {agora.year}")
        except Exception:
            pass
        app.root.after(10000, passo)

    passo()


# ---------------------------------------------------------------- status
def atualizar_status(app):
    v = getattr(app, "_vis", None)
    if not v:
        return
    cpu = psutil.cpu_percent(None)
    ram = psutil.virtual_memory().percent
    try:
        dsk = psutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\").percent
    except Exception:
        dsk = 0

    _set_bar(v["bar_cpu"], cpu)
    _set_bar(v["bar_ram"], ram)
    _set_bar(v["bar_dsk"], dsk)
    v["val_cpu"].config(text=f"{cpu:.0f}%")
    v["val_ram"].config(text=f"{ram:.0f}%")
    v["val_dsk"].config(text=f"{dsk:.0f}%")

    cor = ERRO if ram >= 90 else ALERTA if ram >= 80 else OK
    v["status"].config(text=f"local · online · CPU {cpu:.0f}% · RAM {ram:.0f}%",
                       fg=cor)


def indicador(app, texto, cor=ERRO):
    v = getattr(app, "_vis", None)
    if v and "lbl_obs" in v:
        v["lbl_obs"].config(text=texto, fg=cor)
