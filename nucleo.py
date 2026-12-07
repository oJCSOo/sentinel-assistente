# -*- coding: utf-8 -*-
"""Núcleo do Sentinel 2.0: caminhos, config, perfil, permissões e utilidades."""
import os, json, datetime, threading, unicodedata

APP = "Sentinel"
VERSAO = "2.0 beta"
PASTA = os.path.join(os.path.expanduser("~"), "Sentinel")
ARQ_CONFIG = os.path.join(PASTA, "config.json")
ARQ_PERFIL = os.path.join(PASTA, "perfil.json")
ARQ_LOG = os.path.join(PASTA, "sentinel.log")
PASTA_REL = os.path.join(PASTA, "relatorios")
PASTA_CACHE = os.path.join(PASTA, "cache")
PORTA_INSTANCIA = 47653
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_trava = threading.RLock()

NIVEIS = ("sempre", "perguntar", "nunca")

# Permissões: "sempre" = faz sem perguntar | "perguntar" = pede seu OK | "nunca" = bloqueado
PERMISSOES_PADRAO = {
    "pesquisar": "sempre",
    "abrir_sites": "sempre",
    "abrir_programas": "sempre",
    "fechar_processos": "perguntar",
    "limpar_temporarios": "perguntar",
    "executar_comandos": "perguntar",
}
PERMISSOES_DESC = {
    "pesquisar": "pesquisar na web (texto, imagens, notícias)",
    "abrir_sites": "abrir sites no navegador",
    "abrir_programas": "abrir programas",
    "fechar_processos": "encerrar processos (inclusive os ociosos que gastam RAM)",
    "limpar_temporarios": "apagar arquivos temporários",
    "executar_comandos": "rodar comandos do Windows (cmd)",
}

CONFIG_PADRAO = {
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
           "modelo_texto": "qwen2.5:3b", "modelo_visao": "qwen2.5vl:3b", "timeout": 120},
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


def carregar_config():
    antigo = _ler_json(ARQ_CONFIG)
    cfg = _mesclar(CONFIG_PADRAO, antigo)
    # migração da versão 1
    if "programas" not in antigo and antigo.get("programas_permitidos"):
        cfg["programas"] = antigo["programas_permitidos"]
    if not cfg["bloqueios"] and antigo.get("sites_bloqueados"):
        cfg["bloqueios"] = antigo["sites_bloqueados"]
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


def nivel(cfg, acao):
    n = cfg["permissoes"].get(acao, "perguntar")
    return n if n in NIVEIS else "perguntar"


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
