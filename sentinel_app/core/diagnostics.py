# -*- coding: utf-8 -*-
"""Diagnóstico local, somente leitura, do computador que executa o Sentinel."""
import datetime
import json
import os
import platform
import uuid

import psutil


def coletar():
    """Retorna métricas resumidas sem coletar comandos, caminhos pessoais ou conteúdo."""
    agora = datetime.datetime.now().astimezone()
    memoria = psutil.virtual_memory()
    swap = psutil.swap_memory()
    raiz = os.environ.get("SystemDrive", os.path.abspath(os.sep)).rstrip("\\/")
    if len(raiz) == 2 and raiz[1] == ":":
        raiz += "\\"
    disco = psutil.disk_usage(raiz)
    cpu = psutil.cpu_percent(interval=0.15)
    frequencia = psutil.cpu_freq()
    bateria = psutil.sensors_battery()
    rede = psutil.net_io_counters()
    processos = []
    for proc in psutil.process_iter(["pid", "name", "memory_percent", "cpu_percent"]):
        try:
            info = proc.info
            processos.append({
                "pid": int(info.get("pid") or 0),
                "nome": str(info.get("name") or "processo")[:80],
                "memoria_pct": round(float(info.get("memory_percent") or 0), 1),
                "cpu_pct": round(float(info.get("cpu_percent") or 0), 1),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess, TypeError, ValueError):
            continue
    processos.sort(key=lambda x: x["memoria_pct"], reverse=True)
    uptime = max(0, int(agora.timestamp() - psutil.boot_time()))
    dados = {
        "coletado_em": agora.isoformat(timespec="seconds"),
        "sistema": {
            "nome": platform.system(),
            "versao": platform.release(),
            "arquitetura": platform.machine(),
            "processador": platform.processor() or platform.machine(),
            "nucleos_fisicos": psutil.cpu_count(logical=False) or 0,
            "nucleos_logicos": psutil.cpu_count(logical=True) or 0,
            "python": platform.python_version(),
        },
        "cpu": {
            "uso_pct": round(cpu, 1),
            "frequencia_mhz": round(frequencia.current, 0) if frequencia else None,
            "nucleos_logicos": psutil.cpu_count(logical=True) or 0,
        },
        "memoria": {
            "total_bytes": memoria.total,
            "usada_bytes": memoria.used,
            "disponivel_bytes": memoria.available,
            "uso_pct": round(memoria.percent, 1),
            "swap_total_bytes": swap.total,
            "swap_usada_bytes": swap.used,
            "swap_pct": round(swap.percent, 1),
        },
        "disco": {
            "unidade": raiz,
            "total_bytes": disco.total,
            "usado_bytes": disco.used,
            "livre_bytes": disco.free,
            "uso_pct": round(disco.percent, 1),
        },
        "bateria": ({
            "disponivel": True,
            "percentual": round(bateria.percent, 1),
            "carregando": bool(bateria.power_plugged),
            "segundos_restantes": bateria.secsleft if bateria.secsleft >= 0 else None,
        } if bateria else {"disponivel": False}),
        "rede": {
            "bytes_enviados": rede.bytes_sent if rede else 0,
            "bytes_recebidos": rede.bytes_recv if rede else 0,
        },
        "tempo_ligado_segundos": uptime,
        "processos_top_memoria": processos[:5],
    }
    alertas = []
    if cpu >= 90:
        alertas.append({"nivel": "alto", "item": "CPU", "mensagem": "Processador com uso muito alto neste instante."})
    if memoria.percent >= 90:
        alertas.append({"nivel": "alto", "item": "Memória RAM", "mensagem": "Memória quase esgotada; feche aplicativos que não está usando."})
    if disco.percent >= 90:
        alertas.append({"nivel": "alto", "item": "Armazenamento", "mensagem": "Pouco espaço livre na unidade do sistema."})
    if swap.percent >= 80:
        alertas.append({"nivel": "medio", "item": "Memória virtual", "mensagem": "Uso elevado de memória virtual; verifique a pressão de RAM."})
    dados["alertas"] = alertas
    dados["resumo"] = "Atenção necessária" if alertas else "Nenhum gargalo crítico detectado"
    return dados


def salvar_relatorio(dados, pasta):
    """Salva uma cópia JSON do diagnóstico em uma pasta local de relatórios."""
    os.makedirs(pasta, exist_ok=True)
    nome = "diagnostico-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6] + ".json"
    destino = os.path.join(pasta, nome)
    temporario = destino + ".tmp"
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)
    os.replace(temporario, destino)
    return destino
