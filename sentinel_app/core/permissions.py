# -*- coding: utf-8 -*-
"""Permissões: níveis, padrões e leitura do nível efetivo."""

NIVEIS = ("sempre", "perguntar", "nunca")

# "sempre" = faz sem perguntar | "perguntar" = pede seu OK | "nunca" = bloqueado
PERMISSOES_PADRAO = {
    "pesquisar": "sempre",
    "abrir_sites": "sempre",
    "abrir_programas": "sempre",
    "fechar_processos": "perguntar",
    "limpar_temporarios": "perguntar",
    "executar_comandos": "perguntar",
}

PERMISSOES_DESC = {
    "pesquisar": "pesquisar na web (texto, imagens, notícias)",
    "abrir_sites": "abrir sites no navegador",
    "abrir_programas": "abrir programas",
    "fechar_processos": "encerrar processos (inclusive os ociosos que gastam RAM)",
    "limpar_temporarios": "apagar arquivos temporários",
    "executar_comandos": "rodar comandos do Windows (cmd)",
}


def nivel(cfg, acao):
    """Nível efetivo de uma ação ('sempre' | 'perguntar' | 'nunca').

    Modo dono (chave ADM): tudo é 'sempre', sem perguntar.
    """
    if cfg.get("dono"):
        return "sempre"
    n = (cfg.get("permissoes") or {}).get(acao, "perguntar")
    return n if n in NIVEIS else "perguntar"
