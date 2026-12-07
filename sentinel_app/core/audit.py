# -*- coding: utf-8 -*-
"""Auditoria: registra cada ação executada pelo Sentinel em JSON Lines."""
import datetime
import json
import os
import threading

from .paths import ARQ_AUDITORIA

_trava = threading.Lock()


def registrar(acao, texto=None, ferramenta=None, nivel=None, resultado="ok",
              detalhe=None, usuario=None, origem="ui", caminho=None):
    """Grava um evento de auditoria. Nunca levanta exceção."""
    rec = {
        "ts": datetime.datetime.now().isoformat(timespec="seconds"),
        "usuario": usuario,
        "origem": origem,
        "acao": acao,
        "ferramenta": ferramenta,
        "nivel": nivel,
        "resultado": resultado,
        "texto": (texto or "")[:500],
        "detalhe": (detalhe if isinstance(detalhe, str) else json.dumps(detalhe, ensure_ascii=False))[:1000]
        if detalhe is not None else None,
    }
    destino = caminho or ARQ_AUDITORIA
    try:
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with _trava:
            with open(destino, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return rec


def ler(caminho=None, limite=None):
    """Lê os registros de auditoria (mais novos por último)."""
    destino = caminho or ARQ_AUDITORIA
    if not os.path.exists(destino):
        return []
    out = []
    try:
        with open(destino, encoding="utf-8") as f:
            for linha in f:
                linha = linha.strip()
                if linha:
                    out.append(json.loads(linha))
    except Exception:
        pass
    return out[-limite:] if limite else out
