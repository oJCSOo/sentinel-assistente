# -*- coding: utf-8 -*-
"""Confere a senha de identidade sem guardar a senha (apenas hash PBKDF2).

Uso normal:  python scripts\\verificar_identidade.py
Digitou a senha certa -> acesso liberado neste PC, sem prazo.
Teste/automacao:  ... --stdin  (le a senha de uma linha do stdin)
"""
import getpass
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from sentinel_app.core import identidade  # noqa: E402


def main():
    if not identidade.existe():
        print("ERRO: arquivo de identidade nao encontrado.")
        return 2
    try:
        identidade._ler(identidade.ARQ)
    except Exception as e:
        print(f"ERRO ao ler identidade: {e}")
        return 2
    if "--stdin" in sys.argv[1:]:
        senha = sys.stdin.readline().rstrip("\r\n")
    else:
        senha = getpass.getpass("Senha do Sentinel: ")
    if not identidade.liberar(senha):
        print("SENHA INCORRETA")
        return 1
    print("IDENTIDADE CONFIRMADA")
    print("Acesso liberado neste PC, sem prazo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
