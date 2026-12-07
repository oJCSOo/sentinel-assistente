# -*- coding: utf-8 -*-
"""Cérebro local: fala com o Ollama (modelo open source rodando localmente) e captura a tela em memória."""
import base64, io, time

_cache = {"t": 0.0, "v": None}


def _url(cfg, caminho):
    return cfg["ia"]["url"].rstrip("/") + caminho


def status(cfg, forcar=False):
    """{'ok': bool, 'modelos': [...]}. Resultado guardado por 30s pra não pesar."""
    if not cfg["ia"]["ativa"]:
        return {"ok": False, "modelos": [], "motivo": "desativada no config"}
    if not forcar and _cache["v"] is not None and time.time() - _cache["t"] < 30:
        return _cache["v"]
    try:
        import requests
        r = requests.get(_url(cfg, "/api/tags"), timeout=1.5)
        r.raise_for_status()
        v = {"ok": True, "modelos": [m["name"] for m in r.json().get("models", [])]}
    except Exception:
        v = {"ok": False, "modelos": [], "motivo": "Ollama não encontrado"}
    _cache.update(t=time.time(), v=v)
    return v


def tem_modelo(cfg, nome):
    st = status(cfg)
    return st["ok"] and any(m == nome or (":" not in nome and m.split(":")[0] == nome) for m in st["modelos"])


def gerar(cfg, prompt, sistema=None, imagem_b64=None, modelo=None, max_tokens=300, keep_alive="2m"):
    import requests
    modelo = modelo or (cfg["ia"]["modelo_visao"] if imagem_b64 else cfg["ia"]["modelo_texto"])
    msgs = [{"role": "system", "content": sistema}] if sistema else []
    m = {"role": "user", "content": prompt}
    if imagem_b64:
        m["images"] = [imagem_b64]
    msgs.append(m)
    r = requests.post(_url(cfg, "/api/chat"), timeout=cfg["ia"]["timeout"], json={
        "model": modelo, "messages": msgs, "stream": False, "keep_alive": keep_alive,
        "options": {"temperature": 0.3, "num_predict": max_tokens}})
    if r.status_code == 404:
        raise RuntimeError(f"Modelo '{modelo}' não instalado. Rode no terminal: ollama pull {modelo}")
    r.raise_for_status()
    return (r.json().get("message", {}).get("content") or "").strip()


def interpretar(cfg, texto, comandos, nome):
    """Devolve ('comando', 'pesquisar x') ou ('resposta', 'texto')."""
    sistema = (f"Você é o Sentinel, assistente pessoal de {nome or 'o usuário'}, rodando no PC dele. "
               "Responda em português do Brasil, curto e direto.")
    prompt = ("Comandos disponíveis:\n" + comandos + "\n\nSe o pedido puder ser atendido por UM desses "
              "comandos, responda SOMENTE com: CMD: <comando completo>\nSe não, responda normalmente.\n\n"
              "Pedido: " + texto)
    r = gerar(cfg, prompt, sistema=sistema, max_tokens=250)
    if r.upper().startswith("CMD:"):
        return "comando", r[4:].strip()
    return "resposta", r


def resumir(cfg, texto):
    return gerar(cfg, "Resuma em até 5 linhas, em português do Brasil, o texto abaixo:\n\n" + texto[:6000],
                 max_tokens=300)


def dicas_do_app(cfg, app):
    return gerar(cfg, f"Dê 5 dicas e atalhos úteis do programa '{app}', em português do Brasil, "
                      "em lista curta (uma linha cada).", max_tokens=300)


def prompt_observacao(nome, recentes):
    ja = " | ".join(recentes) if recentes else "nenhuma"
    return (f'Você é o Sentinel, assistente pessoal do usuário. Ele está usando "{nome}" agora. '
            "Olhe a captura de tela e dê UMA dica curta e útil (máx. 2 frases, português do Brasil): "
            "algo que ele poderia fazer melhor, um erro visível ou um atalho útil para o que está na tela. "
            f"Não descreva a tela. Não repita estas dicas: {ja}. "
            "Se não houver nada realmente útil, responda exatamente: NADA")


def capturar_tela_b64(largura_max=1280, qualidade=70):
    """Captura o monitor principal SÓ na memória (nada é salvo em disco)."""
    import mss
    from PIL import Image
    with mss.mss() as sct:
        shot = sct.grab(sct.monitors[1])
        img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
    if img.width > largura_max:
        img = img.resize((largura_max, int(img.height * largura_max / img.width)))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=qualidade)
    return base64.b64encode(buf.getvalue()).decode()
