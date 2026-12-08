# -*- coding: utf-8 -*-
"""Caminhos e constantes globais do Sentinel."""
import os

APP = "Sentinel"
VERSAO = "0.1.5-alpha.1"

PASTA = os.path.join(os.path.expanduser("~"), "Sentinel")
ARQ_CONFIG = os.path.join(PASTA, "config.json")
ARQ_PERFIL = os.path.join(PASTA, "perfil.json")
ARQ_LOG = os.path.join(PASTA, "sentinel.log")
ARQ_AUDITORIA = os.path.join(PASTA, "auditoria.jsonl")
PASTA_REL = os.path.join(PASTA, "relatorios")
PASTA_CACHE = os.path.join(PASTA, "cache")

PORTA_INSTANCIA = 47653
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
