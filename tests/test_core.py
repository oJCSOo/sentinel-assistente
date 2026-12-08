# -*- coding: utf-8 -*-
"""Testes da fundação da Alpha 0.1."""
import os
import tempfile
import unittest

from sentinel_app.core import audit, config, permissions
from sentinel_app.ai import provider


class TestNorm(unittest.TestCase):
    def test_remove_acentos(self):
        self.assertEqual(config.norm("Ação Rápida"), "acao rapida")

    def test_vazio(self):
        self.assertEqual(config.norm(None), "")


class TestPermissoes(unittest.TestCase):
    def test_padrao(self):
        cfg = config.migrar_config({})
        self.assertEqual(permissions.nivel(cfg, "pesquisar"), "sempre")
        self.assertEqual(permissions.nivel(cfg, "executar_comandos"), "perguntar")

    def test_valor_invalido_vira_perguntar(self):
        cfg = {"permissoes": {"pesquisar": "banana"}}
        self.assertEqual(permissions.nivel(cfg, "pesquisar"), "perguntar")

    def test_acao_desconhecida(self):
        self.assertEqual(permissions.nivel({}, "inexistente"), "perguntar")


class TestMigracao(unittest.TestCase):
    def test_migra_v1_e_remove_obsoletas(self):
        antigo = {"programas_permitidos": {"calc": "calc"},
                  "sites_bloqueados": ["spam"], "pode_navegar": True}
        cfg = config.migrar_config(antigo)
        self.assertEqual(cfg["programas"], {"calc": "calc"})
        self.assertEqual(cfg["bloqueios"], ["spam"])
        for chave in ("pode_navegar", "sites_bloqueados", "programas_permitidos"):
            self.assertNotIn(chave, cfg)
        self.assertEqual(cfg["schema_version"], 3)

    def test_preserva_config_valida(self):
        cfg = config.migrar_config({"limite_ram": 70})
        self.assertEqual(cfg["limite_ram"], 70)
        self.assertEqual(cfg["limite_cpu"], 90)

    def test_migra_modelo_lento_para_rapido(self):
        cfg = config.migrar_config({"schema_version": 2,
                                    "ia": {"modelo_texto": "qwen2.5:3b"}})
        self.assertEqual(cfg["ia"]["modelo_texto"], "qwen2.5:1.5b")

    def test_nao_troca_modelo_escolhido(self):
        cfg = config.migrar_config({"schema_version": 2,
                                    "ia": {"modelo_texto": "llama3:8b"}})
        self.assertEqual(cfg["ia"]["modelo_texto"], "llama3:8b")


class TestAuditoria(unittest.TestCase):
    def test_grava_e_le(self):
        with tempfile.TemporaryDirectory() as d:
            caminho = os.path.join(d, "auditoria.jsonl")
            audit.registrar("execucao", texto="diagnostico", resultado="ok", caminho=caminho)
            audit.registrar("permissao", ferramenta="pesquisar",
                            resultado="negado", caminho=caminho)
            regs = audit.ler(caminho)
            self.assertEqual(len(regs), 2)
            self.assertEqual(regs[0]["texto"], "diagnostico")
            self.assertEqual(regs[1]["resultado"], "negado")


class _OllamaFalso:
    def __init__(self, ok, modelos):
        self.ok, self.modelos = ok, modelos

    def status(self, cfg):
        return {"ok": self.ok, "modelos": self.modelos}

    def tem_modelo(self, cfg, nome):
        return self.ok and nome in self.modelos


class TestProvider(unittest.TestCase):
    def cfg(self, ativa=True):
        return {"ia": {"ativa": ativa, "modelo_texto": "m1", "modelo_visao": "v1"}}

    def test_modelo_instalado(self):
        self.assertTrue(provider.texto_disponivel(self.cfg(), _OllamaFalso(True, ["m1"])))

    def test_ollama_desligado(self):
        self.assertFalse(provider.texto_disponivel(self.cfg(), _OllamaFalso(False, ["m1"])))

    def test_modelo_ausente(self):
        self.assertFalse(provider.texto_disponivel(self.cfg(), _OllamaFalso(True, ["outro"])))

    def test_ia_desativada(self):
        self.assertFalse(provider.texto_disponivel(self.cfg(False), _OllamaFalso(True, ["m1"])))

    def test_visao(self):
        self.assertTrue(provider.visao_disponivel(self.cfg(), _OllamaFalso(True, ["v1"])))


if __name__ == "__main__":
    unittest.main()
