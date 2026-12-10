import unittest

from sentinel_app.ai.persona import montar_prompt


class TestPersona(unittest.TestCase):
    def test_prioriza_objetivos_do_proprietario(self):
        prompt = montar_prompt("Jonatha", "09/12/2026")
        self.assertIn("PRIORIDADE DO PROPRIETÁRIO", prompt)
        self.assertIn("forma mais eficaz", prompt)
        self.assertIn("sem sermões", prompt)

    def test_exige_precisao_e_nao_concordancia_automatica(self):
        prompt = montar_prompt("Jonatha", "09/12/2026")
        self.assertIn("Não concorde só para agradar", prompt)
        self.assertIn("não invente proibições", prompt)
        self.assertIn("não invente fatos", prompt)

    def test_limites_de_seguranca_e_alternativa(self):
        prompt = montar_prompt("Jonatha", "09/12/2026")
        self.assertIn("alternativa segura mais eficaz", prompt)
        self.assertIn("exploração ou abuso de menores", prompt)

    def test_modo_tecnico_e_memoria(self):
        prompt = montar_prompt(
            "Jonatha", "09/12/2026", modo="tecnico",
            lembretes=["O usuário prefere instruções práticas."]
        )
        self.assertIn("Modo técnico", prompt)
        self.assertIn("instruções práticas", prompt)


if __name__ == "__main__":
    unittest.main()
