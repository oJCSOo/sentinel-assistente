# -*- coding: utf-8 -*-
"""Testes da ponte web: chave do dono mascarada no chat e na auditoria."""
import json
import pathlib
import tempfile
import time
import unittest
from unittest import mock

from sentinel_app.core import audit, identidade
from sentinel_app.ui import webapp

CHAVE = "ChaveDeTesteWeb123"


class TestChaveMascarada(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        raiz = pathlib.Path(self.pasta.name)
        self.antigo_dono = identidade.ARQ_DONO
        self.antigo_audit = audit.ARQ_AUDITORIA
        identidade.ARQ_DONO = raiz / "dono.json"
        audit.ARQ_AUDITORIA = str(raiz / "auditoria.jsonl")
        identidade.criar_dono(CHAVE, iteracoes=1000)

    def tearDown(self):
        identidade.ARQ_DONO = self.antigo_dono
        audit.ARQ_AUDITORIA = self.antigo_audit
        self.pasta.cleanup()

    def _esperar_fim(self, motor, segundos=8):
        limite = time.time() + segundos
        eventos = []
        while time.time() < limite:
            eventos += motor.eventos()
            if any(e.get("tipo") == "fim" for e in eventos):
                return eventos
            time.sleep(0.05)
        self.fail("a execução não terminou a tempo")

    def test_chave_ativa_dono_sem_aparecer_no_chat_nem_na_auditoria(self):
        cfg = {"dono": False, "permissoes": {}}
        motor = webapp.Motor(cfg, {"nome": "Teste"})
        motor.enviar(CHAVE)
        eventos = self._esperar_fim(motor)

        self.assertTrue(cfg["dono"])
        usuario = [e for e in eventos if e.get("tipo") == "usuario"]
        self.assertEqual(usuario[0]["texto"], "\u2022" * 6)
        resposta = " ".join(e.get("texto", "") for e in eventos
                            if e.get("tipo") == "mensagem")
        self.assertIn("Acesso de administrador liberado", resposta)
        self.assertIn("dono off", resposta)
        self.assertNotIn(CHAVE.lower(), json.dumps(eventos, ensure_ascii=False).lower())

        linhas = pathlib.Path(audit.ARQ_AUDITORIA).read_text(encoding="utf-8").splitlines()
        registro = json.loads(linhas[-1])
        self.assertEqual(registro["texto"], "chave de administrador")
        self.assertNotIn(CHAVE.lower(), "\n".join(linhas).lower())

    def test_comando_normal_aparece_no_chat(self):
        cfg = {"dono": True, "permissoes": {}}
        motor = webapp.Motor(cfg, {"nome": "Teste"})
        motor.enviar("dono off")
        eventos = self._esperar_fim(motor)

        self.assertFalse(cfg["dono"])
        usuario = [e for e in eventos if e.get("tipo") == "usuario"]
        self.assertEqual(usuario[0]["texto"], "dono off")


if __name__ == "__main__":
    unittest.main()
