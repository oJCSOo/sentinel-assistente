# -*- coding: utf-8 -*-
"""Núcleo do Sentinel: caminhos, configuração, permissões e auditoria."""
from .paths import (APP, VERSAO, PASTA, ARQ_CONFIG, ARQ_PERFIL, ARQ_LOG,
                    ARQ_AUDITORIA, PASTA_REL, PASTA_CACHE, PORTA_INSTANCIA, NO_WINDOW)
from .permissions import NIVEIS, PERMISSOES_PADRAO, PERMISSOES_DESC, nivel
from .config import (CONFIG_PADRAO, PERFIL_PADRAO, log, _mesclar, migrar_config,
                     carregar_config, salvar_config, carregar_perfil, salvar_perfil,
                     norm, saudacao, hoje, fmt_tempo)
from . import audit
from . import contexto

__all__ = [
    "APP", "VERSAO", "PASTA", "ARQ_CONFIG", "ARQ_PERFIL", "ARQ_LOG", "ARQ_AUDITORIA",
    "PASTA_REL", "PASTA_CACHE", "PORTA_INSTANCIA", "NO_WINDOW",
    "NIVEIS", "PERMISSOES_PADRAO", "PERMISSOES_DESC", "nivel",
    "CONFIG_PADRAO", "PERFIL_PADRAO", "log", "_mesclar", "migrar_config",
    "carregar_config", "salvar_config", "carregar_perfil", "salvar_perfil",
    "norm", "saudacao", "hoje", "fmt_tempo", "audit", "contexto",
]
