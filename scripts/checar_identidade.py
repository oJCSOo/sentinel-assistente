# -*- coding: utf-8 -*-
"""Confere se este PC ja foi liberado pela senha de identidade.

Saida: OK (exit 0) ou NAO VERIFICADO (exit 1).
O acesso, uma vez liberado, nao expira. Para revogar: scripts\\bloquear_acesso.py.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from sentinel_app.core import identidade  # noqa: E402


def main():
    if identidade.liberado():
        print("OK")
        return 0
    print("NAO VERIFICADO")
    return 1


if __name__ == "__main__":
    sys.exit(main())
