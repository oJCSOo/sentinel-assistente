# -*- coding: utf-8 -*-
"""Define/troca a senha de identidade guardando apenas o hash PBKDF2."""
import base64
import datetime
import getpass
import hashlib
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQ = Path(os.environ.get("SENTINEL_IDENTIDADE", RAIZ / "security" / "identidade.json"))
TOKEN = Path(os.environ.get("SENTINEL_TOKEN", RAIZ / "security" / ".verificado"))
ITERACOES = 600_000


def main():
    senha = getpass.getpass("Nova senha: ")
    if len(senha) < 8:
        print("Use pelo menos 8 caracteres.")
        return 1
    repetida = getpass.getpass("Repita a nova senha: ")
    if senha != repetida:
        print("As senhas nao conferem.")
        return 1
    salt = os.urandom(16)
    resumo = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), salt, ITERACOES)
    dados = {
        "algoritmo": "pbkdf2_hmac_sha256",
        "iteracoes": ITERACOES,
        "salt": base64.b64encode(salt).decode("ascii"),
        "hash": base64.b64encode(resumo).decode("ascii"),
        "criado": datetime.date.today().isoformat(),
    }
    ARQ.parent.mkdir(parents=True, exist_ok=True)
    ARQ.write_text(json.dumps(dados, indent=2), encoding="utf-8")
    if TOKEN.exists():
        TOKEN.unlink()
    print("Senha atualizada (somente hash).")
    if len(senha) < 12:
        print("Dica: use 12+ caracteres ou uma frase longa.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
