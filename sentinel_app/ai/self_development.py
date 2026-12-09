# -*- coding: utf-8 -*-
"""Motor de autodesenvolvimento controlado do Sentinel."""
import difflib, json, os, re, shutil, subprocess, time, uuid

EXTENSOES = {".py", ".js", ".css", ".html", ".md", ".json", ".toml", ".yml", ".yaml"}
IGNORADOS = {".git", ".venv", "venv", "__pycache__", "node_modules", "dist", "build"}
ARQUIVOS_PROTEGIDOS = {"sentinel_app/ai/self_development.py", "sentinel_app/core/identity.py", "sentinel_app/core/permissions.py"}
LIMITE_ARQUIVO, LIMITE_TOTAL, LIMITE_ARQUIVOS = 150_000, 420_000, 8


class ErroAutodesenvolvimento(ValueError):
    pass


class Autodesenvolvimento:
    def __init__(self, raiz, pasta_backup):
        self.raiz = os.path.realpath(raiz)
        self.pasta_backup = os.path.realpath(pasta_backup)
        self.pendentes = {}

    def _alvo(self, relativo):
        if not isinstance(relativo, str) or not relativo or len(relativo) > 240:
            raise ErroAutodesenvolvimento("Caminho inválido.")
        if "\\" in relativo or relativo.startswith("/") or re.match(r"^[A-Za-z]:", relativo):
            raise ErroAutodesenvolvimento("Use caminhos relativos ao projeto.")
        partes = relativo.split("/")
        if any(p in ("", ".", "..") or p.lower() in IGNORADOS for p in partes):
            raise ErroAutodesenvolvimento("Caminho bloqueado.")
        if relativo.replace("\\", "/").lower() in ARQUIVOS_PROTEGIDOS or partes[0].lower() == "security":
            raise ErroAutodesenvolvimento("Este arquivo protege a identidade e as permissões do Sentinel; exige manutenção manual revisada.")
        nome = partes[-1].lower()
        if nome in (".env", "secrets.json", "credentials.json") or nome.endswith((".key", ".pem", ".p12")):
            raise ErroAutodesenvolvimento("Arquivos de credenciais são protegidos.")
        if os.path.splitext(nome)[1] not in EXTENSOES:
            raise ErroAutodesenvolvimento("Tipo de arquivo não permitido.")
        alvo = os.path.realpath(os.path.join(self.raiz, *partes))
        if os.path.commonpath((self.raiz, alvo)) != self.raiz:
            raise ErroAutodesenvolvimento("Caminho fora do projeto.")
        if os.path.islink(os.path.join(self.raiz, *partes)):
            raise ErroAutodesenvolvimento("Links simbólicos não são permitidos.")
        return alvo

    def contexto(self, pedido="", limite=18_000):
        """Monta contexto seletivo por relevância em vez de varrer texto aleatório."""
        tokens = {x.lower() for x in re.findall(r"[a-zA-Z_]{3,}", pedido)}
        candidatos = []
        fixos = {
            "sentinel.py", "run.py", "requirements.txt", "pyproject.toml",
            "sentinel_app/core/paths.py", "sentinel_app/ui/webapp.py",
            "sentinel_app/ui/app.py", "sentinel_app/ai/provider.py",
            "sentinel_app/ai/ollama.py", "sentinel_app/ai/cloud.py",
        }
        for pasta, dirs, arquivos in os.walk(self.raiz):
            dirs[:] = sorted(d for d in dirs if d.lower() not in IGNORADOS
                             and not d.startswith("."))
            for nome in arquivos:
                ext = os.path.splitext(nome)[1].lower()
                if ext not in EXTENSOES:
                    continue
                relativo = os.path.relpath(os.path.join(pasta, nome), self.raiz).replace(os.sep, "/")
                low = relativo.lower()
                if nome.lower() in (".env", "secrets.json", "credentials.json") or low.endswith((".key", ".pem", ".p12")):
                    continue
                partes = set(re.findall(r"[a-zA-Z_]{3,}", low))
                score = len(tokens & partes) * 5
                if relativo in fixos:
                    score += 20
                if "/tests/" in "/" + low or low.startswith("tests/"):
                    score += 2
                if ext == ".md":
                    score -= 3
                candidatos.append((score, relativo))
        candidatos.sort(key=lambda x: (-x[0], x[1]))
        blocos, total = [], 0
        for _, relativo in candidatos:
            caminho = os.path.join(self.raiz, *relativo.split("/"))
            try:
                with open(caminho, "r", encoding="utf-8") as f:
                    conteudo = f.read(min(16_000, limite - total + 1))
            except (OSError, UnicodeError):
                continue
            bloco = "\\n### " + relativo + "\\n" + conteudo
            if total + len(bloco) > limite:
                continue
            blocos.append(bloco)
            total += len(bloco)
            if total >= limite - 1200:
                break
        return "".join(blocos)

    def propor(self, pedido, cfg, progresso=None):
        pedido = (pedido or "").strip()
        if not pedido or len(pedido) > 3000:
            raise ErroAutodesenvolvimento("Descreva a mudança em até 3.000 caracteres.")
        sistema = (
            "Você é o engenheiro de software do Sentinel. Analise o pedido e o código fornecido. "
            "Responda SOMENTE JSON válido, sem Markdown, no formato "
            '{"resumo":"...","arquivos":[{"caminho":"pasta/arquivo.ext","conteudo":"arquivo COMPLETO"}]}. '
            "Inclua somente arquivos que precisam mudar ou ser criados. Nunca inclua segredos, "
            "credenciais, caminhos absolutos, comandos de shell ou dependências baixadas. "
            "Não alegue que testou. Preserve compatibilidade e segurança. Máximo de 12 arquivos."
        )
        prompt = "PEDIDO DO ADMINISTRADOR:\n" + pedido + "\n\nCÓDIGO-FONTE:\n" + self.contexto()
        provedor = (cfg.get("ia") or {}).get("provedor", "ollama").lower()
        if provedor == "ollama":
            from ..ai import ollama
            cfg_local = dict(cfg)
            cfg_local["ia"] = dict(cfg.get("ia") or {})
            cfg_local["ia"]["num_ctx"] = 4096
            texto = ollama.gerar(cfg_local, prompt, sistema=sistema, max_tokens=3500)
        else:
            from ..ai import cloud
            texto = "".join(cloud.gerar_stream(cfg, prompt, sistema=sistema,
                                                max_tokens=5200, temperatura=0.15))
        informar("validacao", "Verificando a estrutura do plano e os caminhos…")\n        fence = chr(96) * 3
        texto = texto.strip().replace(fence + "json", "").replace(fence, "").strip()
        try:
            plano = json.loads(texto)
        except json.JSONDecodeError as e:
            raise ErroAutodesenvolvimento("A IA não retornou um plano JSON válido. Divida o pedido.") from e
        resumo = str(plano.get("resumo") or "Alterações propostas")[:1200]
        arquivos = plano.get("arquivos")
        if not isinstance(arquivos, list) or not arquivos or len(arquivos) > LIMITE_ARQUIVOS:
            raise ErroAutodesenvolvimento("O plano precisa conter de 1 a 12 arquivos.")
        mudancas, total = [], 0
        for item in arquivos:
            if not isinstance(item, dict):
                raise ErroAutodesenvolvimento("Formato de arquivo inválido.")
            caminho, conteudo = item.get("caminho"), item.get("conteudo")
            alvo = self._alvo(caminho)
            if not isinstance(conteudo, str) or len(conteudo) > LIMITE_ARQUIVO:
                raise ErroAutodesenvolvimento("Conteúdo inválido ou arquivo muito grande.")
            total += len(conteudo)
            if total > LIMITE_TOTAL:
                raise ErroAutodesenvolvimento("Plano excede o limite de conteúdo.")
            anterior = ""
            if os.path.exists(alvo):
                with open(alvo, "r", encoding="utf-8") as f:
                    anterior = f.read(LIMITE_ARQUIVO + 1)
            diff = "".join(difflib.unified_diff(anterior.splitlines(True),
                conteudo.splitlines(True), fromfile="a/" + caminho, tofile="b/" + caminho))
            mudancas.append({"caminho": caminho, "conteudo": conteudo,
                             "novo": not os.path.exists(alvo), "diff": diff[:30000]})
        token = uuid.uuid4().hex
        self.pendentes[token] = {"resumo": resumo, "arquivos": mudancas, "criado": time.time()}
        return {"ok": True, "id": token, "resumo": resumo,
                "arquivos": [{"caminho": x["caminho"], "novo": x["novo"], "diff": x["diff"]}
                             for x in mudancas]}

    def validar(self, caminhos):
        erros = []
        for caminho in caminhos:
            alvo = self._alvo(caminho)
            if caminho.endswith(".py"):
                try:
                    with open(alvo, "r", encoding="utf-8") as f:
                        compile(f.read(), alvo, "exec")
                except (OSError, SyntaxError, UnicodeError) as e:
                    erros.append(caminho + ": " + str(e))
            elif caminho.endswith(".js"):
                node = shutil.which("node")
                if node:
                    try:
                        r = subprocess.run([node, "--check", alvo], capture_output=True,
                                           text=True, timeout=15, cwd=self.raiz)
                        if r.returncode:
                            erros.append(r.stderr[-2000:] or "Erro de sintaxe JavaScript.")
                    except (OSError, subprocess.TimeoutExpired) as e:
                        erros.append(caminho + ": " + str(e))
        return erros

    def aplicar(self, token):
        plano = self.pendentes.pop(token, None)
        if not plano or time.time() - plano["criado"] > 1800:
            raise ErroAutodesenvolvimento("Plano expirado. Gere uma nova proposta.")
        os.makedirs(self.pasta_backup, exist_ok=True)
        backup = os.path.join(self.pasta_backup, time.strftime("%Y%m%d-%H%M%S") + "-" + token[:8])
        os.makedirs(backup, exist_ok=False)
        gravados = []
        try:
            for item in plano["arquivos"]:
                alvo = self._alvo(item["caminho"])
                os.makedirs(os.path.dirname(alvo), exist_ok=True)
                anterior = None
                if os.path.exists(alvo):
                    anterior = os.path.join(backup, item["caminho"].replace("/", os.sep))
                    os.makedirs(os.path.dirname(anterior), exist_ok=True)
                    shutil.copy2(alvo, anterior)
                gravados.append((alvo, anterior))
                temporario = alvo + ".sentinel-tmp"
                with open(temporario, "w", encoding="utf-8", newline="\n") as f:
                    f.write(item["conteudo"])
                os.replace(temporario, alvo)
            erros = self.validar([x["caminho"] for x in plano["arquivos"]])
            if erros:
                raise ErroAutodesenvolvimento("Validação falhou; alterações revertidas:\n" + "\n".join(erros))
            return {"ok": True, "resumo": plano["resumo"],
                    "arquivos": [x["caminho"] for x in plano["arquivos"]],
                    "backup": backup, "validacao": "sintaxe Python/JavaScript aprovada quando disponível"}
        except Exception:
            for alvo, anterior in reversed(gravados):
                try:
                    if anterior and os.path.exists(anterior):
                        os.makedirs(os.path.dirname(alvo), exist_ok=True)
                        shutil.copy2(anterior, alvo)
                    elif os.path.exists(alvo):
                        os.remove(alvo)
                except OSError:
                    pass
            raise
