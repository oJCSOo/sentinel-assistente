# -*- coding: utf-8 -*-
"""Ações de otimização conservadoras e explícitas para aplicativos opcionais."""
import os
import psutil

# Somente aplicativos comuns de usuário; nunca serviços ou componentes do Windows.
APPS_OPCIONAIS = {
    "discord.exe": "Discord",
    "spotify.exe": "Spotify",
    "steam.exe": "Steam",
    "epicgameslauncher.exe": "Epic Games Launcher",
    "battle.net.exe": "Battle.net",
    "teams.exe": "Microsoft Teams",
    "ms-teams.exe": "Microsoft Teams",
    "whatsapp.exe": "WhatsApp",
    "telegram.exe": "Telegram",
}
PROTEGIDOS = {
    "sentinel.exe", "python.exe", "pythonw.exe", "system", "registry",
    "smss.exe", "csrss.exe", "wininit.exe", "services.exe", "lsass.exe",
    "winlogon.exe", "svchost.exe", "explorer.exe", "dwm.exe",
    "audiodg.exe", "sihost.exe", "taskhostw.exe", "fontdrvhost.exe",
    "securityhealthservice.exe", "msmpeng.exe", "MsMpEng.exe".lower(),
}


def listar_candidatos():
    """Lista apenas apps da allowlist; não coleta argumentos ou caminhos dos processos."""
    encontrados = {}
    for proc in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            info = proc.info
            nome = str(info.get("name") or "").strip()
            chave = nome.lower()
            if chave not in APPS_OPCIONAIS or chave in PROTEGIDOS:
                continue
            pid = int(info.get("pid") or 0)
            if pid <= 0 or pid == os.getpid():
                continue
            memoria = info.get("memory_info")
            ram_mb = round(memoria.rss / (1024 * 1024), 1) if memoria else 0.0
            encontrados[pid] = {
                "pid": pid,
                "nome": APPS_OPCIONAIS[chave],
                "processo": nome,
                "ram_mb": ram_mb,
                "aviso": "Feche apenas se não houver downloads, chamadas ou arquivos não salvos.",
            }
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess, TypeError, ValueError):
            continue
    return sorted(encontrados.values(), key=lambda x: x["ram_mb"], reverse=True)


def encerrar(pid, nome_esperado):
    """Encerra graciosamente um único PID allowlisted após confirmação explícita."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return {"ok": False, "erro": "Identificador de processo inválido."}
    if pid <= 0 or pid == os.getpid():
        return {"ok": False, "erro": "Processo protegido."}
    proc = psutil.Process(pid)
    nome_real = proc.name()
    chave = nome_real.lower()
    if chave in PROTEGIDOS or chave not in APPS_OPCIONAIS:
        return {"ok": False, "erro": "Este processo não está na lista de aplicativos opcionais permitidos."}
    if nome_real.lower() != str(nome_esperado or "").lower():
        return {"ok": False, "erro": "O processo mudou desde a análise. Atualize a lista."}
    memoria_mb = round(proc.memory_info().rss / (1024 * 1024), 1)
    try:
        proc.terminate()
        proc.wait(timeout=2.0)
        return {"ok": True, "nome": APPS_OPCIONAIS[chave], "pid": pid,
                "ram_mb": memoria_mb, "metodo": "encerramento normal"}
    except psutil.TimeoutExpired:
        return {"ok": False, "erro": "O aplicativo não encerrou em 2 segundos. Não forcei o encerramento."}
    except psutil.AccessDenied:
        return {"ok": False, "erro": "O Windows negou a permissão para encerrar este aplicativo."}
    except psutil.NoSuchProcess:
        return {"ok": True, "nome": APPS_OPCIONAIS[chave], "pid": pid,
                "ram_mb": memoria_mb, "metodo": "já estava encerrado"}
