# -*- coding: utf-8 -*-
"""Testes isolados dos provedores em nuvem."""
import os
import unittest
from unittest import mock

from sentinel_app.ai import cloud


class TestCloudConfig(unittest.TestCase):
    def cfg(self, provider="openai"):
        return {"ia": {"provedor": provider, "provedores": {}, "timeout": 10}}

    def test_missing_key_reports_environment_variable(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            status = cloud.status(self.cfg("openai"))
        self.assertFalse(status["ok"])
        self.assertIn("OPENAI_API_KEY", status["motivo"])

    def test_key_is_read_from_environment_not_config(self):
        cfg = self.cfg("openai")
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "test-secret"}, clear=True):
            name, base, model, key, env = cloud.configuracao(cfg)
        self.assertEqual(name, "openai")
        self.assertEqual(key, "test-secret")
        self.assertEqual(env, "OPENAI_API_KEY")
        self.assertNotIn("test-secret", repr(cfg))

    def test_custom_provider_requires_url_and_model(self):
        cfg = self.cfg("custom")
        cfg["ia"]["provedores"]["custom"] = {
            "base_url": "https://example.invalid/v1",
            "modelo": "custom-model",
        }
        with mock.patch.dict(os.environ, {"SENTINEL_API_KEY": "test-secret"}, clear=True):
            values = cloud.configuracao(cfg)
        self.assertEqual(values[1], "https://example.invalid/v1")
        self.assertEqual(values[2], "custom-model")

    def test_messages_keep_roles_and_bound_history(self):
        history = [{"role": "user", "content": str(i)} for i in range(20)]
        messages = cloud.mensagens("pergunta", "sistema", history)
        self.assertEqual(messages[0]["role"], "system")
        self.assertEqual(len(messages), 12)
        self.assertEqual(messages[-1]["content"], "pergunta")

    def test_unknown_provider_fails_closed(self):
        with self.assertRaises(ValueError):
            cloud.configuracao(self.cfg("unknown"))


if __name__ == "__main__":
    unittest.main()
