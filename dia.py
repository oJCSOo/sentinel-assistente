# -*- coding: utf-8 -*-
"""Resumo do dia: previsão do tempo, estado do PC, uso de ontem, novidades e dica do dia."""
import datetime
from urllib.parse import quote
import sistema, busca, jogos
from nucleo import saudacao, fmt_tempo

DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro"]
DICAS_DIA = [
    "Reiniciar o PC ao menos uma vez por semana evita lentidão acumulada.",
    "Win+V abre o histórico da área de transferência; Win+Shift+S recorta uma área da tela.",
    "Ctrl+Shift+Esc abre direto o Gerenciador de Tarefas.",
    "Win+Setas organiza as janelas lado a lado; Win+D mostra a área de trabalho.",
    "Regra 20-20-20: a cada 20 minutos, olhe 20 segundos para algo a 6 metros. Poupa a vista.",
    "Faça backup do que importa em dois lugares, e um deles fora do PC.",
    "Não adie as atualizações do Windows e dos drivers por semanas: muitas corrigem falhas de segurança.",
    "Programas que iniciam com o Windows deixam o boot lento: desative os que você não usa (Gerenciador de Tarefas → Inicializar).",
    "Em Configurações → Sistema → Armazenamento você apaga arquivos temporários com poucos cliques.",
    "Use senhas diferentes por site e um gerenciador de senhas.",
    "Win+Ctrl+← / → alterna entre áreas de trabalho virtuais: ótimo pra separar trabalho e lazer.",
    "Levante e alongue por 2 minutos a cada hora. Rende mais no fim do dia.",
]


def data_extenso(d):
    return f"{DIAS[d.weekday()]}, {d.day} de {MESES[d.month - 1]}"


def clima(cidade):
    if not cidade or cidade == "-":
        return None
    try:
        import requests
        r = requests.get("https://wttr.in/" + quote(cidade), params={"format": "j1", "lang": "pt"},
                         headers=busca.UA, timeout=7)
        r.raise_for_status()
        j = r.json()
        cur, hj = j["current_condition"][0], j["weather"][0]
        desc = ((cur.get("lang_pt") or cur.get("weatherDesc") or [{}])[0]).get("value", "")
        chuva = max(int(h.get("chanceofrain", 0)) for h in hj["hourly"])
        return {"temp": int(cur["temp_C"]), "sens": int(cur["FeelsLikeC"]), "desc": desc,
                "max": int(hj["maxtempC"]), "min": int(hj["mintempC"]), "chuva": chuva,
                "uv": int(float(hj.get("uvIndex", 0)))}
    except Exception:
        return None


def dicas_clima(c):
    if not c:
        return []
    t = []
    if c["chuva"] >= 50:
        t.append(f"Chance de chuva {c['chuva']}%: leve guarda-chuva")
    if c["max"] >= 33:
        t.append("Dia quente: beba água e evite o sol forte")
    if c["uv"] >= 8:
        t.append("UV alto: protetor solar")
    if c["min"] <= 15:
        t.append("Vai esfriar: leve um agasalho")
    return t


def montar(cfg, perfil, topicos):
    hoje = datetime.date.today()
    est = sistema.estado_rapido()
    sug = []
    if est["ram"] > cfg["limite_ram"]:
        sug.append(f"RAM em {est['ram']}%: vale fechar o que não está usando.")
    for d, livre in est["discos"].items():
        if livre < cfg["limite_disco_livre"]:
            sug.append(f"Disco {d} com só {livre}% livre: digite 'limpar temporarios'.")
    if est["uptime_h"] > 168:
        sug.append(f"PC ligado há {est['uptime_h']:.0f}h sem reiniciar.")
    ont = perfil["uso_dias"].get((hoje - datetime.timedelta(days=1)).isoformat(), {})
    top = sorted(ont.items(), key=lambda x: -x[1])
    ontem = [{"nome": jogos.nome_amigavel(e), "tempo": fmt_tempo(s)} for e, s in top[:3]]
    noticias, vistos = [], set()
    for t in topicos[:2]:
        try:
            for n in busca.noticias(t, cfg)[:2]:
                if n["url"] not in vistos:
                    vistos.add(n["url"])
                    noticias.append({"titulo": n["titulo"], "site": n["site"], "url": n["url"]})
        except Exception:
            pass
    dica = DICAS_DIA[hoje.toordinal() % len(DICAS_DIA)]
    if top:  # dica do programa que você mais usou ontem
        r = jogos.proxima_dica(top[0][0], perfil["dicas_vistas"])
        if r:
            perfil["dicas_vistas"] = (perfil["dicas_vistas"] + [r[1]])[-300:]
            dica = f"{jogos.nome_amigavel(top[0][0])}: {r[0]}"
    c = clima(perfil.get("cidade"))
    nome = perfil.get("nome") or ""
    return {"saudacao": f"{saudacao()}{', ' + nome if nome else ''}!", "data": data_extenso(hoje),
            "clima": c, "clima_dicas": dicas_clima(c),
            "pc": {"cpu": est["cpu"], "ram": est["ram"], "discos": est["discos"], "sugestoes": sug},
            "ontem": ontem, "noticias": noticias, "dica": dica}
