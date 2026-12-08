# -*- coding: utf-8 -*-
"""Revoga o acesso liberado neste PC (apaga o token de identidade).

Uso:  python scripts\\bloquear_acesso.py
Depois disso, a senha sera pedida de novo.
"""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TOKEN = Path(os.environ.get("SENTINEL_TOKEN", RAIZ / "security" / ".verificado"))


def main():
    if TOKEN.exists():
        TOKEN.unlink()
        print("ACESSO REVOGADO neste PC.")
        print("A senha sera pedida na proxima vez.")
    else:
        print("Nada a revogar: este PC ja estava bloqueado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
