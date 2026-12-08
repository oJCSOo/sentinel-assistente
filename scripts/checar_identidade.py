# -*- coding: utf-8 -*-
"""Confere se este PC ja foi liberado pela senha de identidade.

Saida: OK (exit 0) ou NAO VERIFICADO (exit 1).
O acesso, uma vez liberado, nao expira. Para revogar, rode scripts\\bloquear_acesso.py.
"""
import json
import os
import sys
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
        print("NAO VERIFICADO (token ilegivel)")
        return 1
    if dados.get("ok") is not True:
        print("NAO VERIFICADO")
        return 1
    # Acesso liberado por senha nao expira mais.
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
