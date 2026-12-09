# -*- coding: utf-8 -*-
"""
SENTINEL — assistente pessoal local para Windows.

Uso:
    python sentinel.py              abre a interface (web)
    python sentinel.py --tk         abre a interface antiga (Tkinter)
    python sentinel.py --minimizado inicia escondido na bandeja
    python sentinel.py --version    mostra a versão
"""
from sentinel_app.bootstrap import main

# Antes de qualquer janela: usar a resolucao real (evita imagem esticada/borrada)
try:
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # por monitor (v2)
    except Exception:
        ctypes.windll.user32.SetProcessDPIAware()
except Exception:
    pass

if __name__ == "__main__":
    main()
