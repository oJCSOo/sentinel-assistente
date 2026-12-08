# -*- coding: utf-8 -*-
"""Memória das conversas do Sentinel.

Guarda o que foi falado em `%USERPROFILE%\\Sentinel\\memoria.jsonl` (uma linha
JSON por troca), para o Sentinel lembrar entre sessões. A memória fica só no PC
do usuário e pode ser apagada com "esquecer tudo".
"""
import datetime
import json
import os
import re

from .config import PASTA, norm

ARQ = os.path.join(PASTA, "memoria.jsonl")
LIMITE_TROCA = 600      # caracteres por fala, para não inflar o arquivo
MAX_RECENTES = 10       # falas carregadas ao abrir
MAX_LEMBRANCAS = 3      # trechos antigos injetados no prompt


def _ler_linhas():
    if not os.path.exists(ARQ):
        return []
    saida = []
    try:
        with open(ARQ, encoding="utf-8") as f:
            for linha in f:
                linha = linha.strip()
                if not linha:
                    continue
                try:
                    saida.append(json.loads(linha))
                except Exception:
                    continue
    except OSError:
        return []
    return saida


def registrar(pergunta, resposta):
    """Acrescenta uma troca ao arquivo. Ignora trocas vazias."""
    pergunta, resposta = (pergunta or "").strip(), (resposta or "").strip()
    if not pergunta or not resposta:
        return False
    try:
        os.makedirs(PASTA, exist_ok=True)
        with open(ARQ, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "t": datetime.datetime.now().isoformat(timespec="seconds"),
                "u": pergunta[:LIMITE_TROCA],
                "a": resposta[:LIMITE_TROCA],
            }, ensure_ascii=False) + "\n")
        return True
    except OSError:
        return False


def recentes(n=MAX_RECENTES):
    """Últimas falas no formato da conversa (user/assistant), para retomar o papo."""
    trocas = _ler_linhas()[-max(1, n // 2):]
    msgs = []
    for t in trocas:
        msgs.append({"role": "user", "content": t.get("u") or ""})
        msgs.append({"role": "assistant", "content": t.get("a") or ""})
    return msgs[-n:]


def _palavras(texto):
    return {p for p in re.findall(r"[a-z0-9]{3,}", norm(texto))}


def buscar(termo, n=MAX_LEMBRANCAS):
    """Trechos antigos que tenham a ver com o termo atual (busca por palavras)."""
    alvo = _palavras(termo)
    if not alvo:
        return []
    achados = []
    for t in _ler_linhas():
        texto = (t.get("u") or "") + " " + (t.get("a") or "")
        pontos = len(alvo & _palavras(texto))
        if pontos:
            achados.append((pontos, t.get("t") or "", t.get("u") or "", t.get("a") or ""))
    achados.sort(key=lambda x: (x[0], x[1]), reverse=True)
    vistos, saida = set(), []
    for _, quando, u, a in achados:
        chave = (u[:80], a[:80])
        if chave in vistos:
            continue
        vistos.add(chave)
        saida.append(f"[{quando[:10]}] Usuário: {u}\nSentinel: {a}")
        if len(saida) >= n:
            break
    return saida


def limpar():
    """Apaga a memória deste PC. True se havia arquivo."""
    try:
        if os.path.exists(ARQ):
            os.remove(ARQ)
            return True
    except OSError:
        pass
    return False
