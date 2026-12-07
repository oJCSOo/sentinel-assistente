# -*- coding: utf-8 -*-
"""Confere a senha de identidade sem guardar a senha (apenas hash PBKDF2)."""
import base64
import getpass
import hashlib
import hmac
import json
import os
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQ = Path(os.environ.get("SENTINEL_IDENTIDADE", RAIZ / "security" / "identidade.json"))
TOKEN = Path(os.environ.get("SENTINEL_TOKEN", RAIZ / "security" / ".verificado"))
VALIDADE_MIN = 15


def carregar(caminho):
    with open(caminho, encoding="utf-8-sig") as f:
        return json.load(f)


def conferir(senha, dados):
    salt = base64.b64decode(dados["salt"])
    esperado = base64.b64decode(dados["hash"])
    obtido = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"),
                                 salt, int(dados["iteracoes"]))
    return hmac.compare_digest(obtido, esperado)


def main():
    if not ARQ.exists():
        print("ERRO: arquivo de identidade nao encontrado.")
        return 2
    try:
        dados = carregar(ARQ)
    except Exception as e:
        print(f"ERRO ao ler identidade: {e}")
        return 2
    if "--stdin" in sys.argv[1:]:
        senha = sys.stdin.readline().rstrip("\r\n")
    else:
        senha = getpass.getpass("Senha do Sentinel: ")
    if not conferir(senha, dados):
        print("SENHA INCORRETA")
        return 1
    TOKEN.parent.mkdir(parents=True, exist_ok=True)
    TOKEN.write_text(json.dumps({"ok": True, "expira": time.time() + VALIDADE_MIN * 60}),
                     encoding="utf-8")
    print("IDENTIDADE CONFIRMADA")
    print(f"Liberado por {VALIDADE_MIN} minutos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
