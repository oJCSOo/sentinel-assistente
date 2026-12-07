# -*- coding: utf-8 -*-
"""Painel: servidor local (só 127.0.0.1, com senha aleatória por sessão) + janela do Edge/Chrome em modo app."""
import json, os, secrets, subprocess, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import psutil
import interface
from nucleo import PASTA, log


def _navegador():
    pastas = [os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LocalAppData")]
    for b in pastas:
        for rel in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
            if b and os.path.exists(os.path.join(b, rel)):
                return os.path.join(b, rel)
    return None


def _focar(titulo):
    if os.name != "nt":
        return False
    try:
        import ctypes
        u = ctypes.windll.user32
        h = u.FindWindowW(None, titulo)
        if not h:
            return False
        u.ShowWindow(h, 9)
        u.SetForegroundWindow(h)
        return True
    except Exception:
        return False


class Painel:
    def __init__(self, app):
        self.app = app
        self.token = secrets.token_urlsafe(24)
        self.eventos, self.prox, self.lock = [], 1, threading.Lock()
        self.ping, self.visto = 0.0, False
        self.httpd, self.porta = None, 0

    # ---- eventos (o app escreve, a página lê) ----
    def novo_id(self):
        with self.lock:
            self.prox += 1
            return self.prox

    def evento(self, **ev):
        with self.lock:
            ev["id"] = self.prox
            self.prox += 1
            self.eventos.append(ev)
            if len(self.eventos) > 400:
                del self.eventos[:100]

    def aberta(self):
        return time.time() - self.ping < 4

    # ---- servidor ----
    def iniciar(self):
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.porta = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def parar(self):
        try:
            self.httpd.shutdown()
        except Exception:
            pass

    def url(self):
        return f"http://127.0.0.1:{self.porta}/?t={self.token}"

    def abrir(self):
        if self.aberta() and _focar("Sentinel"):
            return
        exe = _navegador()
        if exe:
            try:
                subprocess.Popen([exe, f"--app={self.url()}", f"--user-data-dir={os.path.join(PASTA, 'ui_perfil')}",
                                  "--no-first-run", "--no-default-browser-check", "--window-size=1240,800"])
                return
            except Exception as e:
                log(f"abrir janela: {e!r}")
        webbrowser.open(self.url())

    def _handler(self):
        P = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _enviar(self, corpo, tipo="application/json", code=200):
                b = corpo if isinstance(corpo, bytes) else json.dumps(corpo, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", tipo + "; charset=utf-8")
                self.send_header("Content-Length", str(len(b)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(b)

            def _ok(self, api=True):
                if self.headers.get("Host", "") not in (f"127.0.0.1:{P.porta}", f"localhost:{P.porta}"):
                    return False
                return (not api) or secrets.compare_digest(self.headers.get("X-Token", ""), P.token)

            def do_GET(self):
                u = urlparse(self.path)
                if u.path == "/":
                    t = parse_qs(u.query).get("t", [""])[0]
                    if not self._ok(False) or not secrets.compare_digest(t, P.token):
                        return self._enviar({"erro": "negado"}, code=403)
                    return self._enviar(interface.HTML.replace("__TOKEN__", P.token).encode("utf-8"), "text/html")
                if not self._ok():
                    return self._enviar({"erro": "negado"}, code=403)
                P.ping, P.visto = time.time(), True
                if u.path == "/api/eventos":
                    try:
                        desde = int(parse_qs(u.query).get("desde", ["0"])[0])
                    except ValueError:
                        desde = 0
                    with P.lock:
                        if desde >= P.prox:
                            desde = 0
                        ev = [e for e in P.eventos if e["id"] > desde]
                        ultimo = ev[-1]["id"] if ev else desde
                    return self._enviar({"eventos": ev, "ultimo": ultimo})
                if u.path == "/api/status":
                    return self._enviar({"cpu": psutil.cpu_percent(None), "ram": psutil.virtual_memory().percent})
                return self._enviar({"erro": "?"}, code=404)

            def do_POST(self):
                if not self._ok():
                    return self._enviar({"erro": "negado"}, code=403)
                try:
                    n = int(self.headers.get("Content-Length", "0"))
                    dados = json.loads(self.rfile.read(min(n, 100_000)) or b"{}")
                except Exception:
                    return self._enviar({"erro": "json"}, code=400)
                P.ping = time.time()
                if self.path == "/api/enviar":
                    P.app.entrada_web(str(dados.get("texto", "")))
                    return self._enviar({"ok": True})
                if self.path == "/api/abrir":
                    url = str(dados.get("url", ""))
                    if url.lower().startswith(("http://", "https://")):
                        P.app.abrir_url(url)
                    return self._enviar({"ok": True})
                return self._enviar({"erro": "?"}, code=404)

        return H
