# -*- coding: utf-8 -*-
"""Confere se a identidade foi validada recentemente (token de 15 min)."""
import json
import os
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TOKEN = Path(os.environ.get("SENTINEL_TOKEN", RAIZ / "security" / ".verificado"))


def main():
    if not TOKEN.exists():
        print("NAO VERIFICADO")
        return 1
    try:
        dados = json.loads(TOKEN.read_text(encoding="utf-8-sig"))
    except Exception:
        print("NAO VERIFICADO")
        return 1
    if dados.get("ok") is True and float(dados.get("expira", 0)) > time.time():
        print("OK")
        return 0
    print("NAO VERIFICADO (expirado)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
