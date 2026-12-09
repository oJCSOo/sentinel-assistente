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
import sys
from pathlib import Path


def _pasta_seguranca():
    """Pasta persistente: no código-fonte, a do repositório; no .exe, ao lado dele."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "security"
    return Path(__file__).resolve().parents[2] / "security"


RAIZ = Path(__file__).resolve().parents[2]
_PASTA = _pasta_seguranca()
ARQ = Path(os.environ.get("SENTINEL_IDENTIDADE", _PASTA / "identidade.json"))
TOKEN = Path(os.environ.get("SENTINEL_TOKEN", _PASTA / ".verificado"))
ARQ_DONO = Path(os.environ.get("SENTINEL_DONO", _PASTA / "dono.json"))


def _copiar_hashes_do_pacote():
    """No executável, leva os hashes empacotados para a pasta persistente."""
    if not getattr(sys, "frozen", False):
        return
    empacotado = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / "security"
    try:
        _PASTA.mkdir(parents=True, exist_ok=True)
        for nome in ("identidade.json", "dono.json"):
            destino, origem = _PASTA / nome, empacotado / nome
            if not destino.exists() and origem.exists():
                destino.write_bytes(origem.read_bytes())
    except Exception:
        pass


_copiar_hashes_do_pacote()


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


# ---------------------------------------------------------------- chave do dono
def _normalizar_chave(texto):
    """Minúsculas e sem espaços: 'ADM . CHAVE' == 'adm.chave'."""
    return "".join((texto or "").lower().split())


def criar_dono(senha, iteracoes=600000):
    """Grava só o hash da chave de dono (nunca o texto). Usado pelo script."""
    salt = os.urandom(16)
    obtido = hashlib.pbkdf2_hmac("sha256", _normalizar_chave(senha).encode("utf-8"),
                                 salt, int(iteracoes))
    ARQ_DONO.parent.mkdir(parents=True, exist_ok=True)
    ARQ_DONO.write_text(json.dumps({
        "algoritmo": "pbkdf2_hmac_sha256",
        "iteracoes": int(iteracoes),
        "salt": base64.b64encode(salt).decode(),
        "hash": base64.b64encode(obtido).decode(),
        "criado": datetime.date.today().isoformat(),
    }, indent=2), encoding="utf-8")
    return True


def e_chave_dono(texto):
    """True se o texto for a chave de dono (sem diferenciar maiúsculas)."""
    try:
        dados = _ler(ARQ_DONO)
        salt = base64.b64decode(dados["salt"])
        esperado = base64.b64decode(dados["hash"])
        obtido = hashlib.pbkdf2_hmac("sha256", _normalizar_chave(texto).encode("utf-8"),
                                     salt, int(dados["iteracoes"]))
        return hmac.compare_digest(obtido, esperado)
    except Exception:
        return False
