import os
import tempfile
import unittest

from sentinel_app.ai.self_development import Autodesenvolvimento, ErroAutodesenvolvimento


class TestAutodesenvolvimento(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "projeto")
        self.backup = os.path.join(self.tmp.name, "backups")
        os.makedirs(self.root)
        self.agent = Autodesenvolvimento(self.root, self.backup)

    def tearDown(self):
        self.tmp.cleanup()

    def test_aceita_arquivo_relativo_permitido(self):
        alvo = self.agent._alvo("sentinel_app/novo.py")
        self.assertTrue(alvo.startswith(self.root))

    def test_bloqueia_traversal(self):
        with self.assertRaises(ErroAutodesenvolvimento):
            self.agent._alvo("../fora.py")

    def test_bloqueia_credenciais(self):
        for caminho in (".env", "config/secrets.json", "private/token.key"):
            with self.subTest(caminho=caminho):
                with self.assertRaises(ErroAutodesenvolvimento):
                    self.agent._alvo(caminho)

    def test_bloqueia_arquivos_de_seguranca(self):
        for caminho in ("sentinel_app/ai/self_development.py", "sentinel_app/core/identity.py", "security/dono.json"):
            with self.subTest(caminho=caminho):
                with self.assertRaises(ErroAutodesenvolvimento):
                    self.agent._alvo(caminho)

    def test_bloqueia_extensao_nao_permitida(self):
        with self.assertRaises(ErroAutodesenvolvimento):
            self.agent._alvo("scripts/rodar.bat")

    def test_valida_sintaxe_python(self):
        os.makedirs(os.path.join(self.root, "sentinel_app"))
        with open(os.path.join(self.root, "sentinel_app", "bom.py"), "w", encoding="utf-8") as f:
            f.write("def correto():\n    return True\n")
        self.assertEqual([], self.agent.validar(["sentinel_app/bom.py"]))

    def test_detecta_sintaxe_python_invalida(self):
        os.makedirs(os.path.join(self.root, "sentinel_app"))
        with open(os.path.join(self.root, "sentinel_app", "ruim.py"), "w", encoding="utf-8") as f:
            f.write("def quebrado(:\n")
        self.assertTrue(self.agent.validar(["sentinel_app/ruim.py"]))


if __name__ == "__main__":
    unittest.main()
