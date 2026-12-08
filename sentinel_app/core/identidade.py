# -*- coding: utf-8 -*-
"""Identidade local: senha guardada só como hash PBKDF2 e liberação por PC.

O acesso, uma vez liberado neste PC, não expira. Para revogar, use
`scripts/bloquear_acesso.py` (ou `identidade.revogar()`).
"""
import base64
import datetime
import hashlib
import hmac
import json
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ARQ = Path(os.environ.get("SENTINEL_IDENTIDADE", RAIZ / "security" / "identidade.json"))
TOKEN = Path(os.environ.get("SENTINEL_TOKEN", RAIZ / "security" / ".verificado"))


def _ler(caminho):
    with open(caminho, encoding="utf-8-sig") as f:
        return json.load(f)


def existe():
    return ARQ.exists()


def conferir(senha):
    """True se a senha bate com o hash salvo."""
    try:
        dados = _ler(ARQ)
        salt = base64.b64decode(dados["salt"])
        esperado = base64.b64decode(dados["hash"])
        obtido = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"),
                                     salt, int(dados["iteracoes"]))
        return hmac.compare_digest(obtido, esperado)
    except Exception:
        return False


def liberado():
    """True se este PC já foi liberado pela senha (não expira)."""
    try:
        return _ler(TOKEN).get("ok") is True
    except Exception:
        return False


def liberar(senha):
    """Confere a senha e, se estiver certa, libera o PC. True em caso de sucesso."""
    if not conferir(senha):
        return False
    TOKEN.parent.mkdir(parents=True, exist_ok=True)
    TOKEN.write_text(json.dumps({
        "ok": True,
        "pc": os.environ.get("COMPUTERNAME", "local"),
        "criado": datetime.datetime.now().isoformat(timespec="seconds"),
        "expira": None,
    }), encoding="utf-8")
    return True


def revogar():
    """Apaga o token deste PC. True se havia algo para revogar."""
    try:
        if TOKEN.exists():
            TOKEN.unlink()
            return True
    except Exception:
        pass
    return False
