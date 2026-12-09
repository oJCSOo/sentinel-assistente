# -*- coding: utf-8 -*-
"""Contexto local do Sentinel: clima, agenda e resumo do dia.

Nada aqui é inventado: se a internet falhar, o clima é omitido; a agenda vem
do arquivo do próprio usuário. O resumo do dia junta data, clima, compromissos
e alertas simples do PC (disco/RAM) para responder "como está o meu dia?".
"""
import datetime
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request

from .config import PASTA, norm

ARQ_AGENDA = os.path.join(PASTA, "agenda.json")
ARQ_CLIMA = os.path.join(PASTA, "clima.json")
VALIDADE_CLIMA = 600  # 10 minutos

DIAS = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
        "sexta-feira", "sábado", "domingo")

_trava = threading.Lock()


# ---------------------------------------------------------------- utilidades
def _ler_json(caminho, padrao):
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return padrao


def _salvar_json(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    tmp = caminho + ".tmp"
    with _trava:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        os.replace(tmp, caminho)


def _agora():
    return datetime.datetime.now()


# ------------------------------------------------------------------- clima
def _buscar_clima(cidade=""):
    alvo = urllib.parse.quote((cidade or "").strip())
    url = f"https://wttr.in/{alvo}?format=j1&lang=pt"
    req = urllib.request.Request(url, headers={"User-Agent": "Sentinel/0.2"})
    with urllib.request.urlopen(req, timeout=8) as r:
        d = json.loads(r.read().decode("utf-8"))
    atual = (d.get("current_condition") or [{}])[0]
    dia = (d.get("weather") or [{}])[0]
    area = ((d.get("nearest_area") or [{}])[0].get("areaName") or [{}])[0]
    return {
        "ok": True,
        "cidade": area.get("value") or cidade or "sua região",
        "temp": int(atual.get("temp_C") or 0),
        "sensacao": int(atual.get("FeelsLikeC") or 0),
        "desc": ((atual.get("lang_pt") or atual.get("weatherDesc") or [{}])[0].get("value") or "").strip(),
        "min": int(dia.get("mintempC") or 0),
        "max": int(dia.get("maxtempC") or 0),
        "chuva": int(((dia.get("hourly") or [{}])[0].get("chanceofrain") or 0)),
        "umidade": int(atual.get("humidity") or 0),
        "vento": int(atual.get("windspeedKmph") or 0),
        "quando": time.time(),
    }


def clima(cidade="", forcar=False):
    """Clima atual (cache de 10 min). Devolve {'ok': False, 'erro': ...} se falhar."""
    if not forcar:
        cache = _ler_json(ARQ_CLIMA, {})
        if cache.get("ok") and time.time() - float(cache.get("quando") or 0) < VALIDADE_CLIMA:
            return cache
    try:
        dados = _buscar_clima(cidade)
        _salvar_json(ARQ_CLIMA, dados)
        return dados
    except Exception as e:
        cache = _ler_json(ARQ_CLIMA, {})
        if cache.get("ok"):
            cache = dict(cache)
            cache["antigo"] = True
            return cache
        return {"ok": False, "erro": str(e)}


def falar_clima(cidade="", forcar=False):
    c = clima(cidade, forcar)
    if not c.get("ok"):
        return ("Não consegui ver o clima agora (sem conexão ou serviço fora do ar).\n"
                "Tente de novo em instantes.")
    extra = " (dado de alguns minutos atrás)" if c.get("antigo") else ""
    return (f"{c['cidade']}: {c['temp']} °C, {c['desc'] or 'sem descrição'}.\n"
            f"Sensação de {c['sensacao']} °C · máx {c['max']} / mín {c['min']} · "
            f"chuva {c['chuva']}% · umidade {c['umidade']}% · vento {c['vento']} km/h{extra}")


# ------------------------------------------------------------------ agenda
def eventos():
    dados = _ler_json(ARQ_AGENDA, [])
    if not isinstance(dados, list):
        return []
    saida = []
    for e in dados:
        if isinstance(e, dict) and (e.get("texto") or "").strip():
            saida.append({"quando": str(e.get("quando") or ""),
                          "texto": str(e.get("texto")).strip()})
    return sorted(saida, key=lambda x: x["quando"])


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M")


def _ler_quando(quando):
    """Devolve datetime ou None. Aceita 15:30, 10/12 15:30, 10/12/2026 15:30."""
    q = (quando or "").strip()
    if not q:
        return None
    agora = _agora()
    # dd/mm[/aaaa] [hh:mm]: o strptime do Python 3.15 recusa %d sem %Y
    # (data ambígua), então essa parte é lida à mão.
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?(?:\s+(\d{1,2}):(\d{2}))?", q)
    if m:
        dia, mes = int(m.group(1)), int(m.group(2))
        ano = int(m.group(3)) if m.group(3) else agora.year
        if ano < 100:
            ano += 2000
        hora = int(m.group(4)) if m.group(4) else 0
        minuto = int(m.group(5)) if m.group(5) else 0
        try:
            return datetime.datetime(ano, mes, dia, hora, minuto)
        except ValueError:
            return None
    formatos = ("%Y-%m-%d %H:%M", "%Y-%m-%d", "%H:%M")
    for f in formatos:
        try:
            d = datetime.datetime.strptime(q, f)
        except ValueError:
            continue
        if f == "%H:%M":
            d = agora.replace(hour=d.hour, minute=d.minute, second=0, microsecond=0)
            if d < agora:
                d += datetime.timedelta(days=1)
        return d
    return None


def adicionar(arg):
    """'15:30 dentista' | '10/12 09:00 reunião' | 'comprar pão'."""
    arg = (arg or "").strip()
    if not arg:
        return "Use: agendar 15:30 dentista"
    partes = arg.split()
    quando, texto = "", arg
    # tenta 1 ou 2 primeiros tokens como data/hora
    for n in (2, 1):
        if len(partes) > n:
            tentativa = " ".join(partes[:n])
            if _ler_quando(tentativa):
                quando, texto = _ler_quando(tentativa), " ".join(partes[n:]).strip()
                break
    if not texto:
        return "Faltou o que agendar. Ex.: agendar 15:30 dentista"
    if not quando:
        quando = _agora().replace(hour=9, minute=0, second=0, microsecond=0)
        if quando < _agora():
            quando += datetime.timedelta(days=1)
    lista = eventos()
    lista.append({"quando": _iso(quando), "texto": texto})
    _salvar_json(ARQ_AGENDA, lista)
    return f"Agendado: {_fmt(quando, texto)}"


def _fmt(quando_iso, texto):
    try:
        d = datetime.datetime.strptime(quando_iso, "%Y-%m-%dT%H:%M")
    except Exception:
        return texto
    hoje = datetime.date.today()
    dia = d.date()
    if dia == hoje:
        prefixo = "hoje"
    elif dia == hoje + datetime.timedelta(days=1):
        prefixo = "amanhã"
    else:
        prefixo = d.strftime("%d/%m")
    if d.hour == 0 and d.minute == 0:
        return f"{prefixo} — {texto}"
    return f"{prefixo} {d:%H:%M} — {texto}"


def remover(arg):
    """Remove pelo número da lista ('desmarcar 2') ou por texto."""
    lista = eventos()
    if not lista:
        return "Sua agenda está vazia."
    arg = (arg or "").strip()
    if arg.isdigit():
        i = int(arg) - 1
        if not 0 <= i < len(lista):
            return "Esse número não existe na agenda."
        alvo = lista[i]
    else:
        achados = [e for e in lista if norm(arg) in norm(e["texto"])]
        if not achados:
            return f"Não achei '{arg}' na agenda."
        alvo = achados[0]
    lista = [e for e in lista if e is not alvo]
    _salvar_json(ARQ_AGENDA, lista)
    return f"Removido: {_fmt(alvo['quando'], alvo['texto'])}"


def hoje():
    d = datetime.date.today()
    return [e for e in eventos() if (e["quando"] or "")[:10] == d.isoformat()]


def proximo():
    agora = _agora()
    for e in eventos():
        try:
            d = datetime.datetime.strptime(e["quando"], "%Y-%m-%dT%H:%M")
        except Exception:
            continue
        if d >= agora:
            return e
    return None


def listar():
    lista = eventos()
    if not lista:
        return ("Sua agenda está vazia.\n"
                "Para marcar: agendar 15:30 dentista   (ou 10/12 09:00 reunião)")
    linhas = ["Sua agenda:"]
    for i, e in enumerate(lista, 1):
        linhas.append(f"  {i}. {_fmt(e['quando'], e['texto'])}")
    linhas.append("\nPara apagar: desmarcar <número>")
    return "\n".join(linhas)


# ------------------------------------------------------------ resumo do dia
def _alertas_pc(limite_disco=10, limite_ram=85):
    alertas = []
    try:
        import psutil
        d = psutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\")
        livre = round(d.free / (1024 ** 3), 1)
        if d.percent >= 100 - limite_disco:
            alertas.append(f"Disco quase cheio: só {livre} GB livres ({d.percent}% usado).")
        m = psutil.virtual_memory()
        if m.percent >= limite_ram:
            alertas.append(f"Memória em {m.percent}% (acima do seu limite de {limite_ram}%).")
    except Exception:
        pass
    return alertas


def resumo_dia(cfg=None):
    cfg = cfg or {}
    agora = _agora()
    linhas = [f"{agora:%d/%m/%Y} — {DIAS[agora.weekday()]}."]

    c = clima(cfg.get("cidade") or "")
    if c.get("ok"):
        linhas.append(f"Clima em {c['cidade']}: {c['temp']} °C, {c['desc'] or 'sem descrição'} "
                      f"(máx {c['max']} / mín {c['min']}, chuva {c['chuva']}%).")
    else:
        linhas.append("Clima: não consegui consultar agora.")

    ev = hoje()
    if ev:
        linhas.append(f"Agenda de hoje ({len(ev)}):")
        for e in ev:
            linhas.append(f"  • {_fmt(e['quando'], e['texto'])}")
    else:
        linhas.append("Agenda de hoje: nada marcado.")
    prox = proximo()
    if prox and prox not in ev:
        linhas.append(f"Próximo compromisso: {_fmt(prox['quando'], prox['texto'])}.")

    alertas = _alertas_pc(int(cfg.get("limite_disco_livre") or 10),
                          int(cfg.get("limite_ram") or 85))
    if alertas:
        linhas.append("Vale sua atenção:")
        linhas.extend(f"  • {a}" for a in alertas)
    else:
        linhas.append("Nada urgente no PC.")
    return "\n".join(linhas)


def linha_idle(cfg=None):
    """Frase curta para a tela inicial (sem travar a interface)."""
    cfg = cfg or {}
    partes = []
    c = clima(cfg.get("cidade") or "")
    if c.get("ok"):
        partes.append(f"{c['cidade']} · {c['temp']} °C · {c['desc']}".strip(" ·"))
    ev = hoje()
    if ev:
        partes.append(f"{len(ev)} compromisso{'s' if len(ev) > 1 else ''} hoje")
    return "   •   ".join(partes)
