# -*- coding: utf-8 -*-
"""Confere a senha de identidade sem guardar a senha (apenas hash PBKDF2).

Uso normal:  python scripts\\verificar_identidade.py
Digitou a senha certa -> acesso liberado neste PC, sem prazo.
Teste/automacao:  ... --stdin  (le a senha de uma linha do stdin)
"""
import base64
import datetime
import getpass
import hashlib
import hmac
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQ = Path(os.environ.get("SENTINEL_IDENTIDADE", RAIZ / "security" / "identidade.json"))
TOKEN = Path(os.environ.get("SENTINEL_TOKEN", RAIZ / "security" / ".verificado"))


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
    TOKEN.write_text(json.dumps({
        "ok": True,
        "pc": os.environ.get("COMPUTERNAME", "local"),
        "criado": datetime.datetime.now().isoformat(timespec="seconds"),
        "expira": None,
    }), encoding="utf-8")
    print("IDENTIDADE CONFIRMADA")
    print("Acesso liberado neste PC, sem prazo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
