# -*- coding: utf-8 -*-
"""Testes da fundação da Alpha 0.1."""
import datetime
import os
import tempfile
import unittest
from unittest import mock

from sentinel_app.core import audit, config, contexto, identidade, memoria, permissions
from sentinel_app.ai import ollama, provider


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
        self.assertEqual(cfg["schema_version"], 5)
        self.assertEqual(cfg["cidade"], "")

    def test_preserva_config_valida(self):
        cfg = config.migrar_config({"limite_ram": 70})
        self.assertEqual(cfg["limite_ram"], 70)
        self.assertEqual(cfg["limite_cpu"], 90)

    def test_migra_modelo_rapido_para_inteligente(self):
        cfg = config.migrar_config({"schema_version": 3,
                                    "ia": {"modelo_texto": "qwen2.5:1.5b"}})
        self.assertEqual(cfg["ia"]["modelo_texto"], "qwen2.5:3b")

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


class TestMemoriaDaConversa(unittest.TestCase):
    def test_historico_entra_antes_da_pergunta(self):
        msgs = ollama._mensagens("e agora?", "sistema", None,
                                 [{"role": "user", "content": "oi"},
                                  {"role": "assistant", "content": "olá"}])
        self.assertEqual([m["role"] for m in msgs], ["system", "user", "assistant", "user"])
        self.assertEqual(msgs[-1]["content"], "e agora?")

    def test_limita_historico_e_ignora_lixo(self):
        antigo = [{"role": "user", "content": str(i)} for i in range(30)]
        msgs = ollama._mensagens("fim", None, None, antigo + [{"role": "x", "content": "nada"}])
        self.assertEqual(len([m for m in msgs if m["role"] != "system"]), 11)
        self.assertEqual(msgs[-1]["content"], "fim")

    def test_corta_mensagem_gigante(self):
        msgs = ollama._mensagens("fim", None, None,
                                 [{"role": "user", "content": "a" * 5000}])
        self.assertEqual(len(msgs[0]["content"]), 800)


class TestChaveDono(unittest.TestCase):
    def setUp(self):
        import pathlib
        self.antigo = identidade.ARQ_DONO
        self.pasta = tempfile.mkdtemp()
        identidade.ARQ_DONO = pathlib.Path(self.pasta) / "dono.json"
        identidade.criar_dono("ChaveDeTeste123", iteracoes=1000)

    def tearDown(self):
        identidade.ARQ_DONO = self.antigo

    def test_aceita_maiusculas_e_minusculas(self):
        self.assertTrue(identidade.e_chave_dono("chavedeteste123"))
        self.assertTrue(identidade.e_chave_dono("CHAVEDETESTE123"))

    def test_recusa_chave_errada(self):
        self.assertFalse(identidade.e_chave_dono("outra chave"))
        self.assertFalse(identidade.e_chave_dono(""))

    def test_modo_dono_libera_qualquer_acao(self):
        cfg = {"dono": True, "permissoes": {"executar_comandos": "nunca"}}
        self.assertEqual(permissions.nivel(cfg, "executar_comandos"), "sempre")

    def test_sem_dono_respeita_as_regras(self):
        cfg = {"permissoes": {"executar_comandos": "nunca"}}
        self.assertEqual(permissions.nivel(cfg, "executar_comandos"), "nunca")


class TestMemoriaPersistente(unittest.TestCase):
    def setUp(self):
        self.antigo = memoria.ARQ
        memoria.ARQ = os.path.join(tempfile.mkdtemp(), "memoria.jsonl")

    def tearDown(self):
        memoria.ARQ = self.antigo

    def test_guarda_e_devolve_ultimas_trocas(self):
        memoria.registrar("meu gato chama Nero", "Boa, Jonatha!")
        memoria.registrar("qual o nome do meu gato?", "Nero.")
        falas = memoria.recentes(4)
        self.assertEqual([m["role"] for m in falas], ["user", "assistant", "user", "assistant"])
        self.assertIn("Nero", falas[-1]["content"])

    def test_busca_lembranca_antiga(self):
        memoria.registrar("meu gato chama Nero", "Anotado.")
        memoria.registrar("qual a previsão do tempo?", "Não sei ainda.")
        achados = memoria.buscar("como está meu gato Nero?")
        self.assertEqual(len(achados), 1)
        self.assertIn("Nero", achados[0])

    def test_limpar_apaga_tudo(self):
        memoria.registrar("oi", "olá")
        self.assertTrue(memoria.limpar())
        self.assertEqual(memoria.recentes(5), [])
        self.assertFalse(memoria.limpar())


class TestContextoLocal(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        self.antigos = (contexto.ARQ_AGENDA, contexto.ARQ_CLIMA)
        contexto.ARQ_AGENDA = os.path.join(self.pasta, "agenda.json")
        contexto.ARQ_CLIMA = os.path.join(self.pasta, "clima.json")

    def tearDown(self):
        contexto.ARQ_AGENDA, contexto.ARQ_CLIMA = self.antigos

    def test_agendar_listar_e_remover(self):
        amanha = (datetime.date.today() + datetime.timedelta(days=1)).strftime("%d/%m")
        self.assertIn("Agendado", contexto.adicionar(f"{amanha} 15:30 dentista"))
        lista = contexto.listar()
        self.assertIn("dentista", lista)
        self.assertIn("15:30", lista)
        self.assertIn("Removido", contexto.remover("dentista"))
        self.assertIn("vazia", contexto.listar())

    def test_resumo_junta_clima_agenda_e_alertas(self):
        hoje = datetime.date.today().strftime("%d/%m")
        contexto.adicionar(f"{hoje} 09:00 reunião")
        clima_ok = {"ok": True, "cidade": "Petrolina", "temp": 31, "desc": "Ensolarado",
                    "max": 39, "min": 25, "chuva": 5}
        with mock.patch.object(contexto, "clima", return_value=clima_ok), \
                mock.patch.object(contexto, "_alertas_pc", return_value=[]):
            texto = contexto.resumo_dia({"limite_disco_livre": 10, "limite_ram": 85})
        self.assertIn("Petrolina", texto)
        self.assertIn("reunião", texto)
        self.assertIn("Nada urgente", texto)

    def test_resumo_sem_internet_nao_inventa_clima(self):
        with mock.patch.object(contexto, "clima", return_value={"ok": False, "erro": "off"}), \
                mock.patch.object(contexto, "_alertas_pc", return_value=[]):
            texto = contexto.resumo_dia({})
        self.assertIn("não consegui consultar", texto)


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
