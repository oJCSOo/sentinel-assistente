# -*- coding: utf-8 -*-
"""Testes da confirmacao de identidade (senha, token permanente e revogacao)."""
import base64
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SCRIPTS = RAIZ / "scripts"
SENHA = "senha-de-teste-123"


class IdentidadeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.identidade = base / "identidade.json"
        self.token = base / ".verificado"
        salt = b"sal-de-teste-0123"
        resumo = hashlib.pbkdf2_hmac("sha256", SENHA.encode("utf-8"), salt, 1000)
        self.identidade.write_text(json.dumps({
            "algoritmo": "pbkdf2_hmac_sha256",
            "iteracoes": 1000,
            "salt": base64.b64encode(salt).decode("ascii"),
            "hash": base64.b64encode(resumo).decode("ascii"),
        }), encoding="utf-8")
        self.env = dict(os.environ)
        self.env["SENTINEL_IDENTIDADE"] = str(self.identidade)
        self.env["SENTINEL_TOKEN"] = str(self.token)

    def tearDown(self):
        self.tmp.cleanup()

    def rodar(self, script, entrada="", args=()):
        comando = [sys.executable, str(SCRIPTS / script), *args]
        if entrada:
            return subprocess.run(
                comando, input=entrada, capture_output=True, text=True,
                env=self.env, timeout=60,
            )
        return subprocess.run(
            comando, capture_output=True, text=True, env=self.env, timeout=60,
            stdin=subprocess.DEVNULL,
        )

    def verificar(self, senha):
        return self.rodar("verificar_identidade.py", senha + "\n", ["--stdin"])

    def checar(self):
        return self.rodar("checar_identidade.py")

    def test_sem_token_nao_verificado(self):
        self.assertEqual(self.checar().returncode, 1)

    def test_senha_errada_nao_libera(self):
        r = self.verificar("errada")
        self.assertEqual(r.returncode, 1)
        self.assertIn("SENHA INCORRETA", r.stdout)
        self.assertFalse(self.token.exists())

    def test_senha_certa_libera_sem_pedir_ok(self):
        r = self.verificar(SENHA)
        self.assertEqual(r.returncode, 0)
        self.assertIn("IDENTIDADE CONFIRMADA", r.stdout)
        self.assertTrue(self.token.exists())
        # Nao ha segunda confirmacao: o token ja basta.
        self.assertEqual(self.checar().returncode, 0)

    def test_acesso_nao_expira(self):
        self.verificar(SENHA)
        dados = json.loads(self.token.read_text(encoding="utf-8"))
        self.assertIsNone(dados["expira"])
        self.assertEqual(self.checar().returncode, 0)

    def test_token_antigo_com_data_vencida_ainda_vale(self):
        # Compatibilidade: token da versao anterior com prazo continua valendo.
        self.token.write_text(json.dumps({"ok": True, "expira": time.time() - 60}),
                              encoding="utf-8")
        self.assertEqual(self.checar().returncode, 0)

    def test_revogar_acesso(self):
        self.verificar(SENHA)
        r = self.rodar("bloquear_acesso.py")
        self.assertEqual(r.returncode, 0)
        self.assertFalse(self.token.exists())
        self.assertEqual(self.checar().returncode, 1)


if __name__ == "__main__":
    unittest.main()
