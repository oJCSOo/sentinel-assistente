# -*- coding: utf-8 -*-
"""Interface web do Sentinel (pywebview) reaproveitando o núcleo do app.

A janela é uma página local (HTML/CSS/JS) com orbe 3D em canvas. O Python
continua fazendo tudo: comandos, IA local, memória, clima e agenda.
"""
import ctypes
import os
import queue
import threading
import time
import uuid
import webbrowser

import webview

from ..core import (APP, VERSAO, audit, carregar_config, carregar_perfil,
                    contexto, identidade, log, memoria, norm, PASTA)
from .app import App

AQUI = os.path.dirname(os.path.abspath(__file__))
PAGINA = os.path.join(AQUI, "web", "index.html")


class Motor(App):
    """App sem Tk: mesma lógica de comandos, saída em eventos para o JS."""

    def __init__(self, cfg, perfil, ao_sair=None):
        self.cfg, self.perfil = cfg, perfil
        self.conversa = memoria.recentes(10)
        self.historico, self.pos_hist = [], 0
        self.resultados = []
        self.aguardando = None
        self.fotos, self.tiles = [], {}
        self.parar = threading.Event()
        self.visivel, self.tray, self.sock = True, None, None
        self.fg_exe, self.ultimo_visto, self.sessoes = None, {}, {}
        self.obs = self.lol = None
        self.minimizado = False
        self.q = queue.Queue()
        self._ao_sair = ao_sair
        self._eventos = []
        self._trava = threading.Lock()

    # ------------------------------------------------------------ eventos
    def _evento(self, tipo, **dados):
        dados["tipo"] = tipo
        with self._trava:
            self._eventos.append(dados)

    def eventos(self):
        with self._trava:
            saida, self._eventos = self._eventos, []
        return saida

    # ------------------------------------------------------- saída de texto
    def dizer(self, texto, tag="sentinel"):
        self._evento("mensagem", texto=str(texto), tag=tag)

    def _pedaco(self, texto):
        self._evento("pedaco", texto=str(texto))

    def ui(self, fn, *a):
        try:
            fn(*a)
        except Exception as e:
            self._evento("mensagem", texto=f"Erro na interface: {e}", tag="erro")

    def _executar(self, fn, texto=None):
        dono_antes = bool(self.cfg.get("dono"))

        def _rotulo_auditoria():
            # Ativação do modo dono acontece pela chave: nunca gravar a chave.
            if not dono_antes and bool(self.cfg.get("dono")):
                return "chave de administrador"
            return texto

        try:
            r = fn()
            audit.registrar("execucao", texto=_rotulo_auditoria(), resultado="ok",
                            detalhe=r, usuario=self.perfil.get("nome"))
            if r:
                self.dizer(r)
            if dono_antes != bool(self.cfg.get("dono")):
                self._evento("admin", ativo=bool(self.cfg.get("dono")))
        except PermissionError as e:
            audit.registrar("execucao", texto=_rotulo_auditoria(), resultado="negado",
                            detalhe=str(e), usuario=self.perfil.get("nome"))
            self.dizer(str(e), "erro")
        except Exception as e:
            audit.registrar("execucao", texto=_rotulo_auditoria(), resultado="erro",
                            detalhe=repr(e), usuario=self.perfil.get("nome"))
            self.dizer(f"Deu erro: {e}", "erro")
        finally:
            self._evento("fim")

    def abrir_url(self, url):
        webbrowser.open(url)
        self._evento("abrir", url=url)

    def _mostrar_cartoes(self, itens):
        self._evento("cartoes", itens=list(itens), grade=False)

    def _mostrar_grade(self, itens):
        self._evento("cartoes", itens=list(itens), grade=True)

    # ------------------------------------------------------------- entrada
    def enviar(self, texto):
        texto = (texto or "").strip()
        if not texto:
            return
        # A chave do dono nunca deve aparecer no chat: a interface recebe o
        # texto já mascarado pelo evento "usuario".
        chave = identidade.e_chave_dono(texto)
        self._evento("usuario", texto="\u2022\u2022\u2022\u2022\u2022\u2022" if chave else texto)
        if self.aguardando:
            h, self.aguardando = self.aguardando, None
            if h(texto):
                return
        n = norm(texto)
        if n == "limpar":
            self.conversa = memoria.recentes(10)
            self._evento("limpar")
            return
        if n == "sair":
            return self.sair()
        threading.Thread(target=self._executar,
                         args=(lambda: self.responder(texto, chave_verificada=chave), texto),
                         daemon=True).start()

    def sair(self):
        self._evento("sair")
        if self._ao_sair:
            threading.Thread(target=self._ao_sair, daemon=True).start()


class Api:
    """Ponte entre o JS e o Motor (chamadas rodam fora da thread da interface)."""

    def __init__(self, motor):
        self._motor = motor
        self._janela = None
        from ..ai.self_development import Autodesenvolvimento
        raiz = os.path.abspath(os.path.join(AQUI, "..", ".."))
        self._autodesenvolvimento = Autodesenvolvimento(
            raiz, os.path.join(PASTA, "backups", "autodesenvolvimento"))
        self._dev_jobs = {}
        self._dev_jobs_lock = threading.Lock()

    # ------------------------------------------------------------- estado
    def estado(self):
        p = self._motor.perfil
        nome = p.get("nome") or ""
        liberado = identidade.liberado()
        log(f"web: estado pedido (nome={nome!r}, liberado={liberado})")
        return {"app": APP, "versao": VERSAO, "nome": nome,
                "dono": bool(self._motor.cfg.get("dono")),
                "liberado": liberado,
                "modelo": self._motor.cfg["ia"]["modelo_texto"]}

    def contexto(self):
        try:
            return {"linha": contexto.linha_idle(self._motor.cfg)}
        except Exception:
            return {"linha": ""}

    def meu_dia(self):
        try:
            return {"texto": contexto.resumo_dia(self._motor.cfg)}
        except Exception as e:
            return {"texto": f"Não consegui montar o resumo: {e}"}

    def ia(self):
        try:
            selecionado = (self._motor.cfg.get("ia", {}).get("provedor") or "ollama").lower()
            if selecionado == "ollama":
                from ..ai import ollama as cerebro
                st = cerebro.status(self._motor.cfg)
                return {"ok": bool(st.get("ok")), "provedor": selecionado,
                        "modelo": self._motor.cfg["ia"]["modelo_texto"], "modelos": st.get("modelos", [])}
            from ..ai import cloud
            st = cloud.status(self._motor.cfg)
            return {"ok": bool(st.get("ok")), "provedor": selecionado,
                    "modelo": st.get("modelo", ""), "erro": st.get("motivo", "")}
        except Exception as e:
            return {"ok": False, "erro": str(e)}
    # ------------------------------------------------------------ entrada
    def enviar(self, texto):
        self._motor.enviar(texto)
        return True

    def eventos(self):
        return self._motor.eventos()

    def selecionar_provedor(self, nome):
        """Troca o provedor selecionado; credenciais permanecem no ambiente."""
        if not self._motor.cfg.get("dono"):
            return {"ok": False, "erro": "Acesso restrito ao modo administrador."}
        nome = (nome or "").strip().lower()
        if nome != "ollama":
            from ..ai.cloud import PROVEDORES
            if nome not in PROVEDORES:
                return {"ok": False, "erro": "Provedor desconhecido."}
        ia = self._motor.cfg.setdefault("ia", {})
        ia["provedor"] = nome
        if nome != "ollama":
            from ..ai.cloud import PROVEDORES
            extras = ia.setdefault("provedores", {}).setdefault(nome, {})
            extras.setdefault("modelo", PROVEDORES[nome]["modelo"])
        from ..core import salvar_config
        salvar_config(self._motor.cfg)
        return {"ok": True, "provedor": nome}

    def codigo_fonte(self, caminho):
        """Entrega apenas arquivos de código permitidos e somente ao dono."""
        if not self._motor.cfg.get("dono"):
            return {"ok": False, "erro": "Acesso restrito ao modo administrador."}
        permitidos = {
            "sentinel.py",
            "sentinel_app/ui/webapp.py",
            "sentinel_app/ui/web/app.js",
            "sentinel_app/ui/web/app.css",
            "sentinel_app/ai/cloud.py",
            "sentinel_app/core/config.py",
        }
        if caminho not in permitidos:
            return {"ok": False, "erro": "Arquivo não permitido."}
        raiz = os.path.abspath(os.path.join(AQUI, "..", ".."))
        alvo = os.path.abspath(os.path.join(raiz, caminho))
        if os.path.commonpath((raiz, alvo)) != raiz:
            return {"ok": False, "erro": "Caminho inválido."}
        try:
            with open(alvo, "r", encoding="utf-8") as arquivo:
                conteudo = arquivo.read(300000)
            return {"ok": True, "conteudo": conteudo}
        except OSError as erro:
            return {"ok": False, "erro": str(erro)}

    def autodesenvolvimento_iniciar(self, pedido):
        """Inicia a geração em segundo plano e devolve imediatamente um identificador."""
        if not self._motor.cfg.get("dono"):
            return {"ok": False, "erro": "Acesso restrito ao modo administrador."}
        pedido = (pedido or "").strip()
        if not pedido:
            return {"ok": False, "erro": "Descreva a melhoria desejada."}
        identificador = uuid.uuid4().hex
        with self._dev_jobs_lock:
            antigos = sorted(self._dev_jobs.items(), key=lambda x: x[1].get("criado", 0))
            for chave, job in antigos[:-8]:
                if job.get("estado") in ("concluido", "erro"):
                    self._dev_jobs.pop(chave, None)
            self._dev_jobs[identificador] = {
                "estado": "iniciando", "etapa": "iniciando",
                "mensagem": "Preparando o engenheiro…", "criado": time.time()
            }

        def atualizar(etapa, mensagem):
            with self._dev_jobs_lock:
                job = self._dev_jobs.get(identificador)
                if job:
                    job.update(estado="executando", etapa=etapa, mensagem=mensagem)

        def executar():
            try:
                resultado = self._autodesenvolvimento.propor(
                    pedido, self._motor.cfg, progresso=atualizar)
                with self._dev_jobs_lock:
                    job = self._dev_jobs.get(identificador)
                    if job:
                        job.update(estado="concluido", etapa="concluido",
                                   mensagem="Proposta pronta para revisão.", resultado=resultado)
            except Exception as erro:
                log(f"autodesenvolvimento assíncrono falhou: {erro!r}")
                with self._dev_jobs_lock:
                    job = self._dev_jobs.get(identificador)
                    if job:
                        job.update(estado="erro", etapa="erro", mensagem=str(erro))

        threading.Thread(target=executar, name="SentinelDev", daemon=True).start()
        return {"ok": True, "job_id": identificador}

    def autodesenvolvimento_status(self, identificador):
        if not self._motor.cfg.get("dono"):
            return {"ok": False, "erro": "Acesso restrito ao modo administrador."}
        with self._dev_jobs_lock:
            job = self._dev_jobs.get(str(identificador or ""))
            if not job:
                return {"ok": False, "erro": "Tarefa não encontrada ou expirada."}
            return {"ok": True, **dict(job)}

    def otimizador_listar(self):
        if not self._motor.cfg.get("dono"):
            return {"ok": False, "erro": "Acesso restrito ao modo administrador."}
        try:
            from ..core import system_optimizer
            return {"ok": True, "processos": system_optimizer.listar_candidatos()}
        except Exception as erro:
            return {"ok": False, "erro": str(erro)}

    def otimizador_encerrar(self, pid, nome):
        if not self._motor.cfg.get("dono"):
            return {"ok": False, "erro": "Acesso restrito ao modo administrador."}
        try:
            from ..core import system_optimizer
            resultado = system_optimizer.encerrar(pid, nome)
            audit.registrar("otimizador_pc", texto=f"encerrar {nome} PID {pid}",
                            resultado="ok" if resultado.get("ok") else "negado",
                            detalhe=resultado.get("metodo") or resultado.get("erro"),
                            usuario=self._motor.perfil.get("nome"))
            return resultado
        except Exception as erro:
            audit.registrar("otimizador_pc", texto=f"encerrar PID {pid}",
                            resultado="erro", detalhe=str(erro),
                            usuario=self._motor.perfil.get("nome"))
            return {"ok": False, "erro": str(erro)}

    def autodesenvolvimento_propor(self, pedido):
        """Gera uma proposta de código; não altera arquivos."""
        if not self._motor.cfg.get("dono"):
            return {"ok": False, "erro": "Acesso restrito ao modo administrador."}
        try:
            return self._autodesenvolvimento.propor(pedido, self._motor.cfg)
        except Exception as erro:
            log(f"autodesenvolvimento: proposta falhou: {erro!r}")
            return {"ok": False, "erro": str(erro)}

    def autodesenvolvimento_aplicar(self, identificador):
        """Aplica somente um plano pendente após confirmação explícita na interface."""
        if not self._motor.cfg.get("dono"):
            return {"ok": False, "erro": "Acesso restrito ao modo administrador."}
        try:
            resultado = self._autodesenvolvimento.aplicar(identificador)
            audit.registrar("autodesenvolvimento", texto=", ".join(resultado["arquivos"]),
                            resultado="ok", detalhe=resultado.get("resumo"),
                            usuario=self._motor.perfil.get("nome"))
            return resultado
        except Exception as erro:
            audit.registrar("autodesenvolvimento", texto="aplicar plano", resultado="erro",
                            detalhe=str(erro), usuario=self._motor.perfil.get("nome"))
            return {"ok": False, "erro": str(erro)}

    def diagnostico_sistema(self):
        """Coleta métricas locais somente em sessão administrativa."""
        if not self._motor.cfg.get("dono"):
            return {"ok": False, "erro": "Acesso restrito ao modo administrador."}
        try:
            from ..core import diagnostics
            dados = diagnostics.coletar()
            audit.registrar("diagnostico_sistema", texto="coleta de métricas locais",
                            resultado="ok", detalhe=dados.get("resumo"),
                            usuario=self._motor.perfil.get("nome"))
            return {"ok": True, "dados": dados}
        except Exception as erro:
            audit.registrar("diagnostico_sistema", texto="coleta",
                            resultado="erro", detalhe=str(erro),
                            usuario=self._motor.perfil.get("nome"))
            return {"ok": False, "erro": str(erro)}

    def exportar_diagnostico(self):
        """Gera relatório JSON local, sem enviar dados para a rede."""
        if not self._motor.cfg.get("dono"):
            return {"ok": False, "erro": "Acesso restrito ao modo administrador."}
        try:
            from ..core import diagnostics
            dados = diagnostics.coletar()
            destino = diagnostics.salvar_relatorio(dados, os.path.join(PASTA, "relatorios"))
            audit.registrar("exportar_diagnostico", texto="relatório local",
                            resultado="ok", detalhe=os.path.basename(destino),
                            usuario=self._motor.perfil.get("nome"))
            return {"ok": True, "arquivo": destino, "nome": os.path.basename(destino)}
        except Exception as erro:
            return {"ok": False, "erro": str(erro)}

    def entrar(self, senha):
        ok = identidade.liberar(senha or "")
        return {"ok": ok}

    def definir_nome(self, nome):
        nome = (nome or "").strip()[:30]
        if nome:
            self._motor.perfil["nome"] = nome
            from ..core import salvar_perfil
            salvar_perfil(self._motor.perfil)
        return {"ok": bool(nome)}

    def abrir(self, url):
        if isinstance(url, str) and url.lower().startswith(("http://", "https://")):
            webbrowser.open(url)
            return {"ok": True}
        return {"ok": False}

    def minimizar(self):
        if self._janela:
            self._janela.minimize()

    def sair(self):
        self._motor.sair()

    def fechar(self):
        if self._janela:
            self._janela.destroy()


def _diagnostico(janela):
    """Loga o estado da ponte JS quando SENTINEL_DIAG=1 (só para diagnóstico)."""
    for _ in range(6):
        time.sleep(2)
        try:
            info = janela.evaluate_js(
                "JSON.stringify({pywebview: typeof window.pywebview,"
                " api: !!(window.pywebview && window.pywebview.api),"
                " sub: (document.querySelector('#sub') || {}).innerText})")
            log(f"web: diagnostico {info}")
            if info and '"api":true' in info:
                return
        except Exception as e:
            log(f"web: diagnostico falhou {e!r}")


def iniciar(cfg=None, perfil=None):
    cfg = cfg or carregar_config()
    perfil = perfil or carregar_perfil()
    janela_ref = {}

    def ao_sair():
        try:
            if janela_ref.get("janela"):
                janela_ref["janela"].destroy()
        except Exception:
            pass

    motor = Motor(cfg, perfil, ao_sair)
    api = Api(motor)

    # pré-carrega o modelo para a primeira resposta ser rápida
    try:
        from ..ai import ollama as cerebro
        threading.Thread(target=cerebro.aquecer, args=(cfg,), daemon=True).start()
    except Exception:
        pass

    # ocupa a área útil da tela (sem cobrir a barra de tarefas)
    class _RECT(ctypes.Structure):
        _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                    ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

    area = _RECT()
    try:
        if not ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(area), 0):
            raise OSError("SystemParametersInfoW")
        pos_x, pos_y = area.left, area.top
        largura, altura = area.right - area.left, area.bottom - area.top
    except Exception:
        pos_x = pos_y = 0
        largura = ctypes.windll.user32.GetSystemMetrics(0)
        altura = ctypes.windll.user32.GetSystemMetrics(1)

    janela = webview.create_window(
        f"{APP} {VERSAO}", url=PAGINA, js_api=api,
        width=largura, height=altura, x=pos_x, y=pos_y,
        min_size=(1024, 640), background_color="#04080f",
        frameless=True, easy_drag=False, text_select=True,
    )
    log(f"web: janela {largura}x{altura} em ({pos_x},{pos_y})")
    api._janela = janela
    janela_ref["janela"] = janela
    if os.environ.get("SENTINEL_DIAG"):
        threading.Thread(target=_diagnostico, args=(janela,), daemon=True).start()
    webview.start(gui="edgechromium", debug=False)
    return 0

