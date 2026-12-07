# -*- coding: utf-8 -*-
"""Sistema: diagnóstico do PC, limpeza, janela ativa, autostart, atalhos e ícone."""
import os, sys, json, time, socket, subprocess, datetime, tempfile
from collections import Counter
import psutil
from ..core import APP, PASTA_REL, PORTA_INSTANCIA, NO_WINDOW, log


def pasta_do_programa():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(sys.argv[0]))


# ---------------- diagnóstico ----------------
def estado_rapido():
    discos = {}
    for p in psutil.disk_partitions():
        if "cdrom" in p.opts or not p.fstype:
            continue
        try:
            discos[p.mountpoint] = round(100 - psutil.disk_usage(p.mountpoint).percent, 1)
        except Exception:
            pass
    return {"cpu": psutil.cpu_percent(interval=1), "ram": psutil.virtual_memory().percent,
            "discos": discos, "uptime_h": round((time.time() - psutil.boot_time()) / 3600, 1)}


def processos_pesados(cfg, ignorar_exe=None):
    protegidos = {x.lower() for x in cfg["protegidos"]}
    if ignorar_exe:
        protegidos.add(ignorar_exe.lower())
    procs = list(psutil.process_iter(["pid", "name", "memory_info"]))
    for p in procs:
        try:
            p.cpu_percent(None)
        except Exception:
            pass
    time.sleep(1)
    saida = []
    for p in procs:
        try:
            ram_mb = p.info["memory_info"].rss / 1024 / 1024
            if ram_mb < cfg["ram_minima_processo_mb"]:
                continue
            cpu = p.cpu_percent(None)
            nome = p.info["name"] or "?"
            saida.append({"pid": p.info["pid"], "nome": nome, "ram_mb": round(ram_mb), "cpu": cpu,
                          "ocioso": cpu < 1.0 and nome.lower() not in protegidos})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return sorted(saida, key=lambda x: x["ram_mb"], reverse=True)[:15]


def programas_de_inicio():
    itens = []
    if os.name != "nt":
        return itens
    import winreg
    for raiz in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(raiz, r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
                i = 0
                while True:
                    nome, valor, _ = winreg.EnumValue(k, i)
                    itens.append({"nome": nome, "comando": str(valor)[:120]})
                    i += 1
        except OSError:
            pass
    return itens


def erros_do_windows(horas=24, maximo=40):
    if os.name != "nt":
        return []
    cmd = ("[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;"
           "Get-WinEvent -FilterHashtable @{LogName='System','Application'; Level=1,2; "
           "StartTime=(Get-Date).AddHours(-" + str(horas) + ")} -MaxEvents " + str(maximo) +
           " -ErrorAction SilentlyContinue | Select-Object "
           "@{n='hora';e={$_.TimeCreated.ToString('s')}},ProviderName,Id,"
           "@{n='msg';e={($_.Message -split \"`n\")[0]}} | ConvertTo-Json -Compress")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                           capture_output=True, timeout=60, creationflags=NO_WINDOW)
        txt = r.stdout.decode("utf-8", errors="replace").strip()
        if not txt:
            return []
        d = json.loads(txt)
        return d if isinstance(d, list) else [d]
    except Exception as e:
        log(f"erros_do_windows: {e}")
        return []


def diagnostico_completo(cfg, ignorar_exe=None):
    est = estado_rapido()
    rel = {"data": datetime.datetime.now().isoformat(timespec="seconds"), "estado": est,
           "processos": processos_pesados(cfg, ignorar_exe), "inicio": programas_de_inicio(),
           "erros": erros_do_windows(), "sugestoes": []}
    s = rel["sugestoes"]
    if est["ram"] > cfg["limite_ram"]:
        s.append(f"RAM em {est['ram']}%. Vale fechar o que estiver ocioso.")
    if est["cpu"] > cfg["limite_cpu"]:
        s.append(f"CPU em {est['cpu']}%. Algum processo pode estar travado.")
    ociosos = [p for p in rel["processos"] if p["ocioso"]]
    if ociosos:
        s.append(f"{len(ociosos)} processo(s) parados ocupando {sum(p['ram_mb'] for p in ociosos)} MB: "
                 + ", ".join(p["nome"] for p in ociosos))
    for d, livre in est["discos"].items():
        if livre < cfg["limite_disco_livre"]:
            s.append(f"Disco {d} com só {livre}% livre.")
    if est["uptime_h"] > 168:
        s.append(f"PC ligado há {est['uptime_h']}h sem reiniciar. Reiniciar costuma ajudar.")
    if len(rel["inicio"]) > 10:
        s.append(f"{len(rel['inicio'])} programas iniciam com o Windows: pode deixar o boot lento.")
    if len(rel["erros"]) >= 10:
        s.append("Muitos erros no log do Windows nas últimas 24h (digite 'erros').")
    return rel


def salvar_relatorio(rel):
    os.makedirs(PASTA_REL, exist_ok=True)
    caminho = os.path.join(PASTA_REL, datetime.datetime.now().strftime("diag_%Y%m%d_%H%M%S.json"))
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(rel, f, ensure_ascii=False, indent=2)
    return caminho


def fmt_processos(lista, limite=10):
    if not lista:
        return "Nenhum processo acima do limite de RAM configurado."
    return "\n".join(f"  [{p['pid']}] {p['nome']}: {p['ram_mb']} MB, CPU {p['cpu']}%"
                     + ("  <- parado" if p["ocioso"] else "") for p in lista[:limite])


def fmt_erros(erros):
    if not erros:
        return "Nenhum erro crítico nas últimas 24h."
    cont = Counter((e.get("ProviderName", "?"), e.get("Id", "?")) for e in erros)
    ultimo = {}
    for e in erros:
        ultimo.setdefault((e.get("ProviderName", "?"), e.get("Id", "?")), e)
    return "\n".join(f"  {n}x {p} (id {i}): {(ultimo[(p, i)].get('msg') or '')[:110]}"
                     for (p, i), n in cont.most_common(6))


def fmt_diagnostico(rel):
    e = rel["estado"]
    L = [f"CPU {e['cpu']}%  |  RAM {e['ram']}%  |  ligado há {e['uptime_h']}h",
         "Discos: " + (", ".join(f"{d} {l}% livre" for d, l in e["discos"].items()) or "n/d"),
         "", "Maiores consumidores de RAM:", fmt_processos(rel["processos"], 8), "",
         f"Programas no início do Windows: {len(rel['inicio'])}",
         f"Erros críticos em 24h: {len(rel['erros'])}", ""]
    L += (["Sugestões:"] + [f"  - {x}" for x in rel["sugestoes"]]) if rel["sugestoes"] \
        else ["Tudo certo por aqui."]
    return "\n".join(L)


# ---------------- janela ativa / processos ----------------
def janela_ativa():
    """(nome_do_exe, título_da_janela) do programa em foco, ou None."""
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        hwnd = u.GetForegroundWindow()
        if not hwnd:
            return None
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        n = u.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(hwnd, buf, n + 1)
        return psutil.Process(pid.value).name(), buf.value
    except Exception:
        return None


def processo_rodando(exe):
    exe = exe.lower()
    for p in psutil.process_iter(["name"]):
        try:
            if (p.info["name"] or "").lower() == exe:
                return True
        except psutil.Error:
            pass
    return False


# ---------------- limpeza e comandos ----------------
def limpar_temporarios(apagar=False, dias=1):
    """Só arquivos de pastas temporárias com mais de `dias` dias. Retorna (qtd, bytes, falhas)."""
    pastas = {tempfile.gettempdir()}
    if os.name == "nt":
        pastas.add(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "Temp"))
    limite = time.time() - dias * 86400
    qtd = total = falhas = 0
    for pasta in pastas:
        for raiz, _, arquivos in os.walk(pasta):
            for a in arquivos:
                c = os.path.join(raiz, a)
                try:
                    st = os.stat(c)
                    if st.st_mtime > limite:
                        continue
                    if apagar:
                        os.remove(c)
                    qtd += 1
                    total += st.st_size
                except OSError:
                    falhas += 1
    return qtd, total, falhas


def executar_comando(cmd, timeout=60):
    enc = "utf-8"
    if os.name == "nt":
        try:
            import ctypes
            enc = f"cp{ctypes.windll.kernel32.GetOEMCP()}"
        except Exception:
            enc = "cp850"
    r = subprocess.run(cmd, shell=True, capture_output=True, timeout=timeout, creationflags=NO_WINDOW)
    return r.returncode, (r.stdout + r.stderr).decode(enc, errors="replace").strip()[:3000]


# ---------------- autostart, atalhos, ícone, instância única ----------------
def comando_execucao(minimizado):
    if getattr(sys, "frozen", False):
        return sys.executable, ("--minimizado" if minimizado else "")
    py = sys.executable
    pw = os.path.join(os.path.dirname(py), "pythonw.exe")
    if os.path.exists(pw):
        py = pw
    return py, f'"{os.path.abspath(sys.argv[0])}"' + (" --minimizado" if minimizado else "")


def autostart(acao):
    if os.name != "nt":
        return "Autostart só funciona no Windows."
    import winreg
    alvo, args = comando_execucao(True)
    valor = f'"{alvo}" {args}'.strip()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run",
                            0, winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE) as k:
            if acao == "on":
                winreg.SetValueEx(k, APP, 0, winreg.REG_SZ, valor)
                return "Pronto: o Sentinel vai iniciar junto com o Windows (escondido na bandeja)."
            if acao == "off":
                try:
                    winreg.DeleteValue(k, APP)
                    return "Removido do início do Windows."
                except FileNotFoundError:
                    return "Ele não estava no início do Windows."
            try:
                winreg.QueryValueEx(k, APP)
                return "Autostart: LIGADO."
            except FileNotFoundError:
                return "Autostart: desligado."
    except OSError as e:
        return f"Não consegui mexer no registro: {e}"


def criar_atalhos():
    if os.name != "nt":
        return "Atalhos só no Windows."
    alvo, args = comando_execucao(False)
    ico = os.path.join(pasta_do_programa(), "sentinel.ico")
    q = lambda s: s.replace("'", "''")
    ps = ("$w=New-Object -ComObject WScript.Shell;foreach($t in 'Desktop','Programs'){"
          "$d=[Environment]::GetFolderPath($t);$s=$w.CreateShortcut((Join-Path $d 'Sentinel.lnk'));"
          "$s.TargetPath='" + q(alvo) + "';$s.Arguments='" + q(args) + "';"
          "$s.WorkingDirectory='" + q(os.path.dirname(alvo)) + "';$s.Description='Sentinel';")
    if os.path.exists(ico):
        ps += "$s.IconLocation='" + q(ico) + "';"
    ps += "$s.Save()}"
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True,
                           text=True, errors="replace", timeout=30, creationflags=NO_WINDOW)
        return ("Atalhos criados na Área de Trabalho e no Menu Iniciar." if r.returncode == 0
                else "Falhou ao criar atalho: " + (r.stderr or "")[:200])
    except Exception as e:
        return f"Falhou ao criar atalho: {e}"


def desenhar_icone(tam=256):
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    d, k, c = ImageDraw.Draw(img), tam / 256, (0, 229, 255, 255)
    d.ellipse((8 * k, 8 * k, 248 * k, 248 * k), fill=(11, 15, 20, 255), outline=c, width=int(16 * k))
    d.ellipse((80 * k, 80 * k, 176 * k, 176 * k), outline=c, width=int(14 * k))
    d.ellipse((112 * k, 112 * k, 144 * k, 144 * k), fill=c)
    return img


def gerar_icone():
    destino = os.path.join(pasta_do_programa(), "sentinel.ico")
    desenhar_icone().save(destino, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    return destino


def instancia_unica():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", PORTA_INSTANCIA))
        s.listen(2)
        return s
    except OSError:
        try:
            c = socket.create_connection(("127.0.0.1", PORTA_INSTANCIA), timeout=1)
            c.send(b"mostrar")
            c.close()
        except OSError:
            pass
        return None
