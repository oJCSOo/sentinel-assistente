# -*- coding: utf-8 -*-
"""Define a chave de DONO do Sentinel (acesso total, sem restrições).

Uso normal:  python scripts\\definir_chave_dono.py
Automacao:   ... --stdin  (le a chave de uma linha do stdin)

A chave vale em qualquer PC que tenha o repositorio: security/dono.json guarda
somente o hash PBKDF2. Digitar a chave no chat ativa o modo dono.
"""
import getpass
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from sentinel_app.core import identidade  # noqa: E402


def main():
    if "--stdin" in sys.argv[1:]:
        chave = sys.stdin.readline().rstrip("\r\n")
    else:
        chave = getpass.getpass("Nova chave de dono: ")
        repetir = getpass.getpass("Repita a chave: ")
        if chave != repetir:
            print("As chaves nao conferem.")
            return 1
    if len(chave) < 6:
        print("Chave curta demais (minimo 6 caracteres).")
        return 1
    identidade.criar_dono(chave)
    print("CHAVE DE DONO DEFINIDA")
    print(f"Guardada so como hash em: {identidade.ARQ_DONO}")
    print("Digite a chave no chat do Sentinel para ativar o acesso total.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
