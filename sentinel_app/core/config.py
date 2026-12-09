# -*- coding: utf-8 -*-
"""Configuração persistente, perfil do usuário e utilidades de texto."""
import datetime
import json
import os
import threading
import unicodedata

from .paths import APP, VERSAO, PASTA, ARQ_CONFIG, ARQ_PERFIL, ARQ_LOG, ARQ_AUDITORIA
from .permissions import NIVEIS, PERMISSOES_PADRAO, PERMISSOES_DESC

_trava = threading.RLock()

CONFIG_PADRAO = {
    "schema_version": 6,
    "dono": False,
    "cidade": "",              # vazio = descobre pela internet (wttr.in)
    "intervalo_checagem": 60,
    "limite_ram": 85,
    "limite_cpu": 90,
    "limite_disco_livre": 10,
    "checagens_seguidas": 3,
    "intervalo_entre_alertas": 900,
    "ram_minima_processo_mb": 300,
    "regiao_busca": "br-pt",
    "busca_segura": "moderate",   # filtro do DuckDuckGo: "off" | "moderate" | "on"  (você decide)
    "max_resultados": 6,
    "max_caracteres_pagina": 4000,
    "miniaturas": True,
    "novidades_ao_iniciar": "perguntar",
    "permissoes": dict(PERMISSOES_PADRAO),
    # Você manda: termos ou sites que o Sentinel não pode pesquisar/abrir (vazio = sem limites).
    "bloqueios": [],
    "programas": {
        "calculadora": "calc",
        "bloco de notas": "notepad",
        "explorador": "explorer",
        "gerenciador de tarefas": "taskmgr",
    },
    "protegidos": ["system", "explorer.exe", "svchost.exe", "csrss.exe", "wininit.exe",
                   "winlogon.exe", "lsass.exe", "services.exe", "dwm.exe",
                   "python.exe", "pythonw.exe", "sentinel.exe", "ollama.exe"],
    "ia": {"ativa": True, "url": "http://127.0.0.1:11434",
           "modelo_texto": "qwen2.5:3b", "modelo_visao": "qwen2.5vl:3b", "timeout": 120,\n           "provedor": "ollama", "modo_resposta": "normal", "provedores": {}},
    "observacao": {"intervalo_s": 30, "largura_max": 1280, "dicas_max_por_hora": 20,
                   "titulos_nunca_capturar": ["senha", "password", "banco", "bank", "pix",
                                              "login", "entrar", "carteira", "wallet"]},
    "ajuda_apps": {"ativa": True, "minutos_para_oferecer": 3, "max_desconhecidos_por_dia": 2},
    "lol": {"ativo": True, "porta": 2999},
}

PERFIL_PADRAO = {
    "nome": "",
    "consentimento_uso": None,   # None = ainda não perguntei | True | False
    "uso": {},                   # exe -> segundos totais
    "uso_dias": {},              # data -> exe -> segundos
    "apps": {},                  # exe -> preferências
    "buscas": [],
    "dicas_vistas": [],
    "lol_historico": [],
    "novidades_data": "",
}

# Chaves de versões antigas que não devem mais ser persistidas.
_OBSOLETAS = ("pode_encerrar_processos", "pode_abrir_programas", "pode_navegar",
              "sites_bloqueados", "programas_permitidos")


def log(msg):
    try:
        os.makedirs(PASTA, exist_ok=True)
        with open(ARQ_LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")
    except Exception:
        pass


def _mesclar(padrao, novo):
    r = json.loads(json.dumps(padrao))
    for k, v in (novo or {}).items():
        if isinstance(v, dict) and isinstance(r.get(k), dict) and k != "programas":
            r[k] = _mesclar(r[k], v)
        else:
            r[k] = v
    return r


def _salvar_json(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    tmp = caminho + ".tmp"
    with _trava:
        for _ in range(2):
            try:
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(dados, f, ensure_ascii=False, indent=2)
                os.replace(tmp, caminho)
                return
            except RuntimeError:  # dicionário mudou durante a gravação: tenta de novo
                continue


def _ler_json(caminho):
    if os.path.exists(caminho):
        try:
            with open(caminho, encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            log(f"arquivo inválido {caminho}: {e}")
    return {}


def migrar_config(antigo):
    """Aplica defaults, migra a v1 e remove chaves obsoletas."""
    antigo = antigo or {}
    cfg = _mesclar(CONFIG_PADRAO, antigo)
    if "programas" not in antigo and antigo.get("programas_permitidos"):
        cfg["programas"] = antigo["programas_permitidos"]
    if not cfg["bloqueios"] and antigo.get("sites_bloqueados"):
        cfg["bloqueios"] = antigo["sites_bloqueados"]
    for velho in _OBSOLETAS:
        cfg.pop(velho, None)
    # v3: modelo de texto mais rápido; v4: volta ao 3b (mais inteligente) já que
    # agora a resposta aparece em streaming e não precisa esperar terminar.
    if int(antigo.get("schema_version") or 1) < 4:
        if cfg["ia"].get("modelo_texto") in (None, "", "qwen2.5:1.5b"):
            cfg["ia"]["modelo_texto"] = "qwen2.5:3b"
    # v5: contexto local (cidade para o clima)
    cfg.setdefault("cidade", "")
    ia = cfg.setdefault("ia", {})\n    ia.setdefault("provedor", "ollama")\n    ia.setdefault("modo_resposta", "normal")\n    ia.setdefault("provedores", {})\n    cfg["schema_version"] = 6
    return cfg


def carregar_config():
    cfg = migrar_config(_ler_json(ARQ_CONFIG))
    salvar_config(cfg)
    return cfg


def salvar_config(cfg):
    _salvar_json(ARQ_CONFIG, cfg)


def carregar_perfil():
    perfil = _mesclar(PERFIL_PADRAO, _ler_json(ARQ_PERFIL))
    corte = (datetime.date.today() - datetime.timedelta(days=45)).isoformat()
    perfil["uso_dias"] = {d: v for d, v in perfil["uso_dias"].items() if d >= corte}
    return perfil


def salvar_perfil(perfil):
    _salvar_json(ARQ_PERFIL, perfil)


def norm(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn").strip()


def saudacao():
    h = datetime.datetime.now().hour
    return "Bom dia" if 5 <= h < 12 else "Boa tarde" if 12 <= h < 18 else "Boa noite"


def hoje():
    return datetime.date.today().isoformat()


def fmt_tempo(seg):
    m = int(seg // 60)
    h, m = divmod(m, 60)
    if h and m:
        return f"{h}h {m}min"
    return f"{h}h" if h else f"{m}min"
