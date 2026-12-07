# -*- coding: utf-8 -*-
"""Catálogo de ferramentas do Sentinel.

Cada ferramenta declara seu nome, o que faz e qual permissão controla seu uso.
O registro é a base para adicionar novas ferramentas sem tocar no núcleo.
"""
from dataclasses import dataclass
from typing import Optional

from ..core.permissions import PERMISSOES_DESC


@dataclass(frozen=True)
class Ferramenta:
    nome: str
    descricao: str
    permissao: Optional[str] = None


REGISTRO = {}


def registrar(ferramenta):
    REGISTRO[ferramenta.nome] = ferramenta
    return ferramenta


def obter(nome):
    return REGISTRO.get(nome)


def listar():
    return sorted(REGISTRO.values(), key=lambda f: f.nome)


# Ferramentas que exigem permissão explícita.
for _nome, _desc in PERMISSOES_DESC.items():
    registrar(Ferramenta(_nome, _desc, _nome))

# Ferramentas de leitura (não exigem confirmação).
for _nome, _desc in (
    ("diagnostico", "diagnóstico do PC"),
    ("processos", "listar processos pesados"),
    ("erros", "ler erros do log do Windows"),
    ("inicio", "listar programas de inicialização"),
    ("apps", "listar programas mais usados"),
    ("hora", "informar a hora"),
    ("data", "informar a data"),
):
    registrar(Ferramenta(_nome, _desc, None))
