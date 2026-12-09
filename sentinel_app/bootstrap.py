# -*- coding: utf-8 -*-
"""Ponto de entrada do Sentinel: argumentos, instância única e inicialização."""
import sys

from .core import APP, VERSAO, carregar_config, carregar_perfil, salvar_config, salvar_perfil, log
from .platform import windows as sistema
from .ui.app import App


def main():
    a = sys.argv[1:]
    if "--version" in a or "-V" in a:
        return print(f"{APP} {VERSAO}")
    if "--gerar-icone" in a:
        return print(sistema.gerar_icone())
    if "--instalar" in a:
        return print(sistema.autostart("on"))
    if "--remover" in a:
        return print(sistema.autostart("off"))
    if "--atalho" in a:
        return print(sistema.criar_atalhos())
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    cfg, perfil = carregar_config(), carregar_perfil()
    # O modo administrador é temporário: nunca deve sobreviver ao encerramento.
    if cfg.get("dono"):
        cfg["dono"] = False
        salvar_config(cfg)
        log("modo administrador encerrado na inicialização; nova chave necessária")
    if perfil.get("dono"):
        perfil["dono"] = False
        salvar_perfil(perfil)
    sock = sistema.instancia_unica()
    if sock is None:
        return
    if "--tk" in a:
        try:
            App(cfg, perfil, "--minimizado" in a, sock).rodar()
        except Exception as e:
            log(f"falha fatal: {e!r}")
            raise
        return
    try:
        from .ui import webapp
        webapp.iniciar(cfg, perfil)
    except Exception as e:
        log(f"interface web indisponível ({e!r}); usando Tkinter")
        try:
            App(cfg, perfil, "--minimizado" in a, sock).rodar()
        except Exception as e2:
            log(f"falha fatal: {e2!r}")
            raise


if __name__ == "__main__":
    main()
