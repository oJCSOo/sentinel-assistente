import json
import os
import tempfile
import unittest
from unittest.mock import patch

from sentinel_app.core import diagnostics


class TestDiagnostico(unittest.TestCase):
    def test_coleta_retorna_secoes_esperadas(self):
        dados = diagnostics.coletar()
        for chave in ("coletado_em", "sistema", "cpu", "memoria", "disco",
                      "bateria", "rede", "tempo_ligado_segundos",
                      "processos_top_memoria", "alertas", "resumo"):
            self.assertIn(chave, dados)
        self.assertGreaterEqual(dados["cpu"]["uso_pct"], 0)
        self.assertLessEqual(dados["cpu"]["uso_pct"], 100)
        self.assertLessEqual(len(dados["processos_top_memoria"]), 5)

    def test_relatorio_json_e_criado(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = diagnostics.salvar_relatorio({"ok": True}, pasta)
            self.assertTrue(os.path.isfile(caminho))
            with open(caminho, encoding="utf-8") as arquivo:
                self.assertEqual({"ok": True}, json.load(arquivo))

    def test_alertas_quando_recursos_estao_no_limite(self):
        with patch.object(diagnostics.psutil, "cpu_percent", return_value=97), \
             patch.object(diagnostics.psutil, "virtual_memory") as ram, \
             patch.object(diagnostics.psutil, "swap_memory") as swap, \
             patch.object(diagnostics.psutil, "disk_usage") as disco, \
             patch.object(diagnostics.psutil, "process_iter", return_value=[]):
            ram.return_value = type("Mem", (), {"total": 100, "used": 97, "available": 3, "percent": 97})()
            swap.return_value = type("Swap", (), {"total": 100, "used": 90, "percent": 90})()
            disco.return_value = type("Disk", (), {"total": 100, "used": 95, "free": 5, "percent": 95})()
            dados = diagnostics.coletar()
        itens = {x["item"] for x in dados["alertas"]}
        self.assertTrue({"CPU", "Memória RAM", "Armazenamento", "Memória virtual"}.issubset(itens))


if __name__ == "__main__":
    unittest.main()
