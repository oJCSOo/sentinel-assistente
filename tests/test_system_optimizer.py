import unittest
from unittest.mock import patch

from sentinel_app.core import system_optimizer


class FakeProcess:
    def __init__(self, pid, name, memory=50 * 1024 * 1024):
        self.pid = pid
        self._name = name
        self._memory = memory
        self.terminated = False

    def name(self):
        return self._name

    def memory_info(self):
        return type("Mem", (), {"rss": self._memory})()

    def terminate(self):
        self.terminated = True

    def wait(self, timeout=None):
        return 0


class TestOtimizador(unittest.TestCase):
    def test_lista_somente_apps_allowlisted(self):
        itens = [
            {"pid": 22, "name": "Discord.exe", "memory_info": type("Mem", (), {"rss": 104857600})()},
            {"pid": 23, "name": "svchost.exe", "memory_info": type("Mem", (), {"rss": 2048})()},
        ]
        with patch.object(system_optimizer.psutil, "process_iter", return_value=[type("P", (), {"info": x})() for x in itens]):
            dados = system_optimizer.listar_candidatos()
        self.assertEqual([22], [x["pid"] for x in dados])
        self.assertEqual("Discord", dados[0]["nome"])

    def test_bloqueia_processo_fora_da_allowlist(self):
        with patch.object(system_optimizer.psutil, "Process", return_value=FakeProcess(5, "svchost.exe")):
            r = system_optimizer.encerrar(5, "svchost.exe")
        self.assertFalse(r["ok"])

    def test_encerramento_gracioso_de_app_permitido(self):
        proc = FakeProcess(42, "Discord.exe")
        with patch.object(system_optimizer.psutil, "Process", return_value=proc):
            r = system_optimizer.encerrar(42, "Discord.exe")
        self.assertTrue(r["ok"])
        self.assertTrue(proc.terminated)

    def test_recusa_nome_divergente(self):
        with patch.object(system_optimizer.psutil, "Process", return_value=FakeProcess(42, "Steam.exe")):
            r = system_optimizer.encerrar(42, "Discord.exe")
        self.assertFalse(r["ok"])


if __name__ == "__main__":
    unittest.main()
