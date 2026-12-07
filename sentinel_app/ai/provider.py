# -*- coding: utf-8 -*-
"""Abstração de provedores de IA, independente do modelo usado."""


def texto_disponivel(cfg, ollama):
    """True quando há Ollama ativo E o modelo de texto configurado instalado."""
    ia = cfg.get("ia") or {}
    if not ia.get("ativa"):
        return False
    if not ollama.status(cfg).get("ok"):
        return False
    return bool(ollama.tem_modelo(cfg, ia.get("modelo_texto", "")))


def visao_disponivel(cfg, ollama):
    """True quando há Ollama ativo E o modelo de visão configurado instalado."""
    ia = cfg.get("ia") or {}
    if not ia.get("ativa"):
        return False
    if not ollama.status(cfg).get("ok"):
        return False
    return bool(ollama.tem_modelo(cfg, ia.get("modelo_visao", "")))
