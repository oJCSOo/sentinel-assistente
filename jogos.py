# -*- coding: utf-8 -*-
"""Programas conhecidos, dicas e acompanhamento de partida de League of Legends (API oficial local)."""
import time, random, datetime

IGNORAR_EXE = {"explorer.exe", "sentinel.exe", "python.exe", "pythonw.exe", "searchhost.exe",
               "shellexperiencehost.exe", "lockapp.exe", "applicationframehost.exe", "textinputhost.exe",
               "startmenuexperiencehost.exe", "taskmgr.exe", "systemsettings.exe", "cmd.exe",
               "powershell.exe", "conhost.exe", "windowsterminal.exe", "idle"}

# cat: jogo | navegador | dev | office | criacao | social | launcher   (obs = pode oferecer observar a tela)
CONHECIDOS = {
    "league of legends.exe": {"nome": "League of Legends", "cat": "jogo", "lol": True},
    "leagueclient.exe": {"nome": "Cliente do LoL", "cat": "launcher"},
    "valorant-win64-shipping.exe": {"nome": "Valorant", "cat": "jogo", "obs": True},
    "cs2.exe": {"nome": "Counter-Strike 2", "cat": "jogo", "obs": True},
    "dota2.exe": {"nome": "Dota 2", "cat": "jogo", "obs": True},
    "gta5.exe": {"nome": "GTA V", "cat": "jogo", "obs": True},
    "fortniteclient-win64-shipping.exe": {"nome": "Fortnite", "cat": "jogo", "obs": True},
    "chrome.exe": {"nome": "Chrome", "cat": "navegador"},
    "msedge.exe": {"nome": "Edge", "cat": "navegador"},
    "firefox.exe": {"nome": "Firefox", "cat": "navegador"},
    "brave.exe": {"nome": "Brave", "cat": "navegador"},
    "code.exe": {"nome": "VS Code", "cat": "dev", "obs": True},
    "excel.exe": {"nome": "Excel", "cat": "office", "obs": True},
    "winword.exe": {"nome": "Word", "cat": "office", "obs": True},
    "powerpnt.exe": {"nome": "PowerPoint", "cat": "office", "obs": True},
    "photoshop.exe": {"nome": "Photoshop", "cat": "criacao", "obs": True},
    "blender.exe": {"nome": "Blender", "cat": "criacao", "obs": True},
    "obs64.exe": {"nome": "OBS Studio", "cat": "criacao"},
    "discord.exe": {"nome": "Discord", "cat": "social"},
    "steam.exe": {"nome": "Steam", "cat": "launcher"},
}

DICAS_APP = {
    "chrome.exe": ["Ctrl+Shift+T reabre a última aba fechada.",
                   "Shift+Esc abre o gerenciador de tarefas do navegador e mostra qual aba gasta mais RAM.",
                   "Em Configurações → Desempenho, ative a Economia de memória pra abas paradas pesarem menos."],
    "msedge.exe": ["Ctrl+Shift+T reabre a última aba fechada.", "Shift+Esc mostra qual aba gasta mais RAM."],
    "firefox.exe": ["Ctrl+Shift+T reabre a última aba fechada.", "Ctrl+L vai direto pra barra de endereço."],
    "code.exe": ["Ctrl+P abre qualquer arquivo rapidinho; Ctrl+Shift+P abre todos os comandos.",
                 "Alt+↑/↓ move a linha; Ctrl+D seleciona a próxima ocorrência da palavra.",
                 "Ctrl+` abre o terminal integrado."],
    "excel.exe": ["Ctrl+T transforma o intervalo em tabela; Alt+= soma automático.",
                  "Ctrl+Shift+L liga/desliga filtros; F4 repete a última ação.",
                  "O PROCX substitui o PROCV e é bem mais flexível."],
    "winword.exe": ["Ctrl+Enter insere quebra de página; F4 repete a última ação.",
                    "Use Estilos de título pra gerar o sumário automático."],
    "powerpnt.exe": ["Shift+F5 apresenta a partir do slide atual.", "Ctrl+D duplica o objeto/slide selecionado."],
    "photoshop.exe": ["Ctrl+J duplica a camada; Ctrl+Alt+Z desfaz vários passos.",
                      "Alt + roda do mouse dá zoom no ponto do cursor."],
    "blender.exe": ["Shift+A adiciona objetos; Tab alterna modo de edição; N abre o painel lateral."],
    "obs64.exe": ["Grave em MKV e use Arquivo → Remux pra MP4: não perde a gravação se travar.",
                  "Prefira o encoder de hardware (NVENC) pra pesar menos no jogo."],
    "discord.exe": ["Ctrl+K abre a troca rápida de canal/conversa.",
                    "Em Voz e vídeo, ative a supressão de ruído."],
    "steam.exe": ["Se um jogo travar: botão direito → Propriedades → Arquivos instalados → Verificar integridade."],
}
DICAS_CAT = {"jogo": ["Feche navegador e apps pesados antes de jogar: libera RAM e CPU.",
                      "Ative o Modo de Jogo do Windows (Configurações → Jogos).",
                      "Atualize o driver da placa de vídeo pelo site do fabricante.",
                      "Use tela cheia sem bordas se quiser que eu apareça com avisos durante o jogo."]}


def nome_amigavel(exe):
    i = CONHECIDOS.get(exe.lower())
    return i["nome"] if i else exe.rsplit(".", 1)[0].title()


def proxima_dica(exe, vistas):
    """Devolve (texto, chave) da próxima dica ainda não vista, ou None."""
    el = exe.lower()
    info = CONHECIDOS.get(el, {})
    lista = DICAS_APP.get(el, []) + DICAS_CAT.get(info.get("cat"), [])
    chaves = [f"{el}:{i}" for i in range(len(lista))]
    if not lista:
        return None
    novas = [i for i, k in enumerate(chaves) if k not in vistas]
    if not novas:
        for k in chaves:
            if k in vistas:
                vistas.remove(k)
        novas = list(range(len(lista)))
    return lista[novas[0]], chaves[novas[0]]


# ---------------- League of Legends (Live Client Data API, local e oficial) ----------------
def buscar_lol(porta=2999, timeout=2):
    try:
        import requests
        try:
            import urllib3
            urllib3.disable_warnings()
        except Exception:
            pass
        r = requests.get(f"https://127.0.0.1:{porta}/liveclientdata/allgamedata", verify=False, timeout=timeout)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None


def _nomes(d):
    out = set()
    for k in ("riotIdGameName", "summonerName", "riotId"):
        v = d.get(k)
        if v:
            out.add(str(v).lower())
            out.add(str(v).split("#")[0].lower())
    return out


def _eu(dados):
    meu = _nomes(dados.get("activePlayer") or {})
    for p in dados.get("allPlayers") or []:
        if _nomes(p) & meu:
            return p
    return None


INICIO_LOL = ["Olhe o minimapa sempre que acabar de last-hitar um minion.",
              "Empurrar a wave sem visão é arriscado: compre ward e fique de olho no jungler inimigo.",
              "Gastou o ouro? Ouro guardado não dá poder: volte à base quando passar de ~1300."]


def analisar_lol(dados, estado, agora=None):
    """Lista de dicas (texto) pra agora, respeitando intervalos entre dicas iguais."""
    agora = agora or time.time()
    cd = estado.setdefault("cd", {})

    def pode(chave, seg):
        if agora - cd.get(chave, 0) >= seg:
            cd[chave] = agora
            return True
        return False

    eu = _eu(dados)
    if not eu:
        return []
    gd = dados.get("gameData") or {}
    t = float(gd.get("gameTime", 0)) / 60.0
    modo = gd.get("gameMode", "")
    sc = eu.get("scores") or {}
    cs, mortes = int(sc.get("creepScore", 0)), int(sc.get("deaths", 0))
    k, a, wards = int(sc.get("kills", 0)), int(sc.get("assists", 0)), float(sc.get("wardScore", 0))
    pos = (eu.get("position") or "").upper()
    ouro = float((dados.get("activePlayer") or {}).get("currentGold", 0))
    dicas = []
    if t < 2.5 and pode("inicio", 99999):
        dicas.append(random.choice(INICIO_LOL))
    if modo == "CLASSIC" and t >= 8:
        cspm = cs / t
        if pos in ("TOP", "MIDDLE", "BOTTOM") and cspm < 5.0 and pode("cs", 420):
            dicas.append(f"Seu farm está em {cspm:.1f} CS/min. Mire em 6+: foque em last hit e não perca ondas.")
        if pos == "JUNGLE" and cspm < 4.0 and pode("csj", 420):
            dicas.append(f"Farm de jungle em {cspm:.1f} CS/min. Limpe os acampamentos entre um gank e outro.")
    if mortes > estado.get("mortes", 0):
        estado["mortes"] = mortes
        if t < 14 and mortes >= 3 and pode("mortes", 300):
            dicas.append(f"{mortes} mortes antes dos 14 min. Jogue mais seguro: olhe o minimapa e recue se o inimigo sumir.")
        elif pode("morte", 300):
            dicas.append("Você morreu: use o tempo morto pra planejar a compra e ver onde está o jungler inimigo.")
    if ouro >= 1300 and t > 4 and not eu.get("isDead") and pode("ouro", 240):
        dicas.append(f"Você está com {int(ouro)} de ouro guardado. Volte à base e gaste.")
    if t >= 12:
        vm = wards / t
        if (pos == "UTILITY" and vm < 1.2 or pos != "UTILITY" and vm < 0.4) and pode("visao", 600):
            dicas.append(f"Visão baixa ({wards:.0f} em {t:.0f} min). Use mais wards: mapa escuro vira gank.")
    if mortes >= 6 and k + a < mortes and pode("kda", 600):
        dicas.append(f"KDA negativo ({k}/{mortes}/{a}). Jogue por objetivos e farm em vez de lutas arriscadas.")
    return dicas


def resumo_lol(dados):
    eu = _eu(dados)
    if not eu:
        return None
    gd = dados.get("gameData") or {}
    t = max(float(gd.get("gameTime", 0)) / 60.0, 0.1)
    sc = eu.get("scores") or {}
    res = None
    for ev in (dados.get("events") or {}).get("Events") or []:
        if ev.get("EventName") == "GameEnd":
            res = ev.get("Result")
    cs, w = int(sc.get("creepScore", 0)), float(sc.get("wardScore", 0))
    return {"data": datetime.date.today().isoformat(), "campeao": eu.get("championName"),
            "pos": eu.get("position"), "modo": gd.get("gameMode"), "k": int(sc.get("kills", 0)),
            "d": int(sc.get("deaths", 0)), "a": int(sc.get("assists", 0)), "cs": cs,
            "cspm": round(cs / t, 1), "visao": round(w, 1), "visao_min": round(w / t, 2),
            "min": round(t, 1), "resultado": res}


def texto_resumo_lol(r, historico):
    L = [f"Fim de partida: {r['campeao']} {r['pos'] or ''} {r['k']}/{r['d']}/{r['a']}, "
         f"{r['cs']} CS ({r['cspm']}/min), visão {r['visao']}, {r['min']} min"
         + (f" — {r['resultado']}" if r["resultado"] else "")]
    melhorar = []
    if r["modo"] == "CLASSIC" and r["pos"] in ("TOP", "MIDDLE", "BOTTOM") and r["cspm"] < 6:
        melhorar.append("farm abaixo de 6 CS/min")
    if r["d"] >= 7:
        melhorar.append(f"muitas mortes ({r['d']})")
    if r["visao_min"] < (1.2 if r["pos"] == "UTILITY" else 0.4) and r["min"] >= 15:
        melhorar.append("pouca visão de mapa")
    L.append("Pra melhorar: " + ", ".join(melhorar) + "." if melhorar else "Sem pontos fracos óbvios nessa partida.")
    ult = [h["cspm"] for h in historico[-5:] if h.get("cspm") is not None]
    if len(ult) >= 3:
        L.append(f"Sua média de CS/min nas últimas {len(ult)} partidas: {sum(ult) / len(ult):.1f}")
    return "\n".join(L)
