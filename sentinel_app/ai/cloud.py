# -*- coding: utf-8 -*-
"""Provedores de IA em nuvem compatíveis com a API Chat Completions.

As chaves nunca são gravadas no config.json: são lidas do ambiente do processo.
"""
import json
import os

import requests

PROVEDORES = {
    "openai": {
        "nome": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "env": "OPENAI_API_KEY",
        "modelo": "gpt-4o-mini",
    },
    "openrouter": {
        "nome": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "env": "OPENROUTER_API_KEY",
        "modelo": "openrouter/free",
    },
    "gemini": {
        "nome": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "env": "GEMINI_API_KEY",
        "modelo": "gemini-2.5-flash",
    },
    "deepseek": {
        "nome": "DeepSeek",
        "base_url": "https://api.deepseek.com",
        "env": "DEEPSEEK_API_KEY",
        "modelo": "deepseek-chat",
    },
    "groq": {
        "nome": "Groq",
        "base_url": "https://api.groq.com/openai/v1",
        "env": "GROQ_API_KEY",
        "modelo": "llama-3.3-70b-versatile",
    },
    "custom": {
        "nome": "API compatível",
        "base_url": "",
        "env": "SENTINEL_API_KEY",
        "modelo": "",
    },
}


def configuracao(cfg):
    ia = cfg.get("ia") or {}
    nome = (ia.get("provedor") or "ollama").lower()
    if nome not in PROVEDORES:
        raise ValueError(f"Provedor desconhecido: {nome}")
    if nome == "ollama":
        raise ValueError("O provedor selecionado é Ollama, não nuvem.")
    padrao = PROVEDORES[nome]
    extras = (ia.get("provedores") or {}).get(nome, {})
    base_url = (extras.get("base_url") or padrao["base_url"]).strip().rstrip("/")
    modelo = (extras.get("modelo") or padrao["modelo"]).strip()
    chave = os.environ.get(padrao["env"], "").strip()
    if not base_url or not modelo:
        raise ValueError(f"Configure a URL e o modelo do provedor {nome}.")
    if not chave:
        raise RuntimeError(
            f"Chave não encontrada. Defina a variável de ambiente {padrao['env']} "
            "no Windows e reinicie o Sentinel."
        )
    return nome, base_url, modelo, chave, padrao["env"]


def status(cfg):
    ia = cfg.get("ia") or {}
    nome = (ia.get("provedor") or "ollama").lower()
    if nome == "ollama":
        return {"ok": False, "provedor": nome, "motivo": "provedor local selecionado"}
    try:
        nome, base, modelo, _, env = configuracao(cfg)
        return {"ok": True, "provedor": nome, "modelo": modelo, "chave_env": env,
                "base_url": base}
    except Exception as e:
        return {"ok": False, "provedor": nome, "motivo": str(e)}


def mensagens(prompt, sistema, historico=None):
    saida = []
    if sistema:
        saida.append({"role": "system", "content": sistema})
    for item in (historico or [])[-10:]:
        papel = item.get("role")
        conteudo = (item.get("content") or "").strip()
        if papel in ("user", "assistant") and conteudo:
            saida.append({"role": papel, "content": conteudo[:4000]})
    saida.append({"role": "user", "content": prompt})
    return saida


def gerar_stream(cfg, prompt, sistema=None, historico=None, max_tokens=500,
                 temperatura=0.4):
    nome, base, modelo, chave, env = configuracao(cfg)
    corpo = {
        "model": modelo,
        "messages": mensagens(prompt, sistema, historico),
        "stream": True,
        "max_tokens": max(1, min(int(max_tokens), 8192)),
        "temperature": float(temperatura),
    }
    headers = {"Authorization": f"Bearer {chave}", "Content-Type": "application/json"}
    if nome == "openrouter":
        headers["X-Title"] = "Sentinel"
    try:
        with requests.post(base + "/chat/completions", headers=headers, json=corpo,
                           stream=True, timeout=(10, int((cfg.get("ia") or {}).get("timeout", 120)))) as r:
            if not r.ok:
                detalhe = ""
                try:
                    detalhe = (r.json().get("error") or {}).get("message", "")
                except Exception:
                    detalhe = (r.text or "")[:500]
                raise RuntimeError(f"{nome}: HTTP {r.status_code}. {detalhe}".strip())
            for linha in r.iter_lines(chunk_size=1, decode_unicode=True):
                if isinstance(linha, bytes):
                    linha = linha.decode("utf-8", "replace")
                if not linha or not linha.startswith("data:"):
                    continue
                dado = linha[5:].strip()
                if dado == "[DONE]":
                    break
                try:
                    evento = json.loads(dado)
                except json.JSONDecodeError:
                    continue
                escolhas = evento.get("choices") or []
                if not escolhas:
                    continue
                delta = (escolhas[0].get("delta") or {}).get("content")
                if isinstance(delta, str) and delta:
                    yield delta
    except requests.RequestException as e:
        raise RuntimeError(f"Falha de conexão com {nome}: {e}") from e


def conversar(cfg, texto, nome, ao_pedaco, historico=None, lembretes=None,
              modo="normal", max_tokens=None):
    import datetime
    ia = cfg.get("ia") or {}
    hoje = datetime.date.today().strftime("%d/%m/%Y")
    sistema = (
        f"Você é o Sentinel, assistente pessoal de {nome or 'o usuário'}. Hoje é {hoje}. "
        "Responda em português brasileiro, com naturalidade, clareza e precisão. "
        "Não invente fatos; quando depender de informação atual, deixe isso claro."
    )
    if modo == "tecnico":
        sistema += (
            " O usuário ativou o modo de resposta técnica: explique com profundidade, "
            "organize por tópicos quando útil, apresente causas, decisões, exemplos práticos, "
            "comandos e consequências. Não omita etapas importantes nem simplifique em excesso."
        )
    else:
        sistema += " Seja direto em perguntas simples e desenvolva quando o assunto exigir."
    if lembretes:
        sistema += "\nContexto anterior relevante (use apenas quando pertinente):\n" + "\n".join(lembretes)
    limite = max_tokens or (1200 if modo == "tecnico" else 500)
    partes = []
    for pedaco in gerar_stream(cfg, texto, sistema, historico, limite):
        partes.append(pedaco)
        if ao_pedaco:
            ao_pedaco(pedaco)
    return "".join(partes).strip()
