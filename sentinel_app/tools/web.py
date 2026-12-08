# -*- coding: utf-8 -*-
"""Busca na web: texto, imagens, notícias, miniaturas (com cache) e leitura de páginas."""
import re, os, io, hashlib, time
from urllib.parse import urljoin, urlparse
from ..core import PASTA_CACHE

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
R1 = r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]*?content=["\']([^"\']+)'
R2 = r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*?(?:property|name)=["\'](?:og:image|twitter:image)["\']'


def site_de(url):
    try:
        h = urlparse(url).netloc.lower()
    except Exception:
        return ""
    return h[4:] if h.startswith("www.") else h


def bloqueado(texto, cfg):
    if cfg.get("dono"):
        return False
    t = (texto or "").lower()
    return any(b.strip() and b.lower() in t for b in cfg["bloqueios"])


def parece_site(t):
    return bool(re.match(r"^(https?://)?[\w-]+(\.[\w-]+)+(/\S*)?$", t.strip(), re.I))


def com_https(u):
    u = u.strip()
    return u if u.lower().startswith(("http://", "https://")) else "https://" + u


def _ddgs():
    try:
        from ddgs import DDGS
    except ImportError:
        try:
            from duckduckgo_search import DDGS
        except ImportError:
            raise RuntimeError("Falta instalar a busca: pip install ddgs")
    return DDGS()


def _checar(termo, cfg):
    if bloqueado(termo, cfg):
        raise PermissionError("Esse tema está nos seus bloqueios (digite 'bloqueios' pra ver).")


def pesquisar(termo, cfg):
    _checar(termo, cfg)
    out = []
    for r in _ddgs().text(termo, region=cfg["regiao_busca"], safesearch=cfg["busca_segura"], max_results=cfg["max_resultados"] + 4):
        url = r.get("href") or r.get("url") or ""
        if url and not bloqueado(url + " " + (r.get("title") or ""), cfg):
            out.append({"titulo": r.get("title", ""), "url": url, "resumo": r.get("body", ""),
                        "site": site_de(url)})
    return out[:cfg["max_resultados"]]


def imagens(termo, cfg):
    _checar(termo, cfg)
    out = []
    for r in _ddgs().images(termo, region=cfg["regiao_busca"], safesearch=cfg["busca_segura"], max_results=cfg["max_resultados"] + 4):
        url = r.get("url") or r.get("image") or ""
        if url and not bloqueado(url + " " + (r.get("title") or ""), cfg):
            out.append({"titulo": r.get("title", ""), "url": url, "img": r.get("thumbnail") or r.get("image"),
                        "site": site_de(url)})
    return out[:cfg["max_resultados"]]


def noticias(termo, cfg):
    _checar(termo, cfg)
    out = []
    for r in _ddgs().news(termo, region=cfg["regiao_busca"], safesearch=cfg["busca_segura"], max_results=cfg["max_resultados"] + 2):
        url = r.get("url") or ""
        if url and not bloqueado(url + " " + (r.get("title") or ""), cfg):
            out.append({"titulo": r.get("title", ""), "url": url, "resumo": r.get("body", ""),
                        "img": r.get("image"), "site": r.get("source") or site_de(url)})
    return out[:cfg["max_resultados"]]


# ---------------- miniaturas ----------------
def _arq(chave):
    return os.path.join(PASTA_CACHE, hashlib.sha1(chave.encode()).hexdigest() + ".png")


def _ler(arq):
    try:
        with open(arq, "rb") as f:
            return f.read()
    except OSError:
        return None


def _gravar(arq, dados):
    try:
        os.makedirs(PASTA_CACHE, exist_ok=True)
        with open(arq, "wb") as f:
            f.write(dados)
    except OSError:
        pass


def miniatura(url_img, tam=(128, 96)):
    """Baixa a imagem, reduz e devolve bytes PNG (ou None)."""
    arq = _arq(url_img + str(tam))
    if os.path.exists(arq):
        return _ler(arq)
    try:
        import requests
        from PIL import Image, ImageFile
        ImageFile.LOAD_TRUNCATED_IMAGES = True
        r = requests.get(url_img, headers=UA, timeout=6, stream=True)
        r.raise_for_status()
        img = Image.open(io.BytesIO(r.raw.read(3_000_000, decode_content=True))).convert("RGB")
        img.thumbnail(tam)
        buf = io.BytesIO()
        img.save(buf, "PNG")
        _gravar(arq, buf.getvalue())
        return buf.getvalue()
    except Exception:
        return None


def miniatura_pagina(url, tam=(128, 96)):
    """Pega a imagem de destaque (og:image) da página e devolve a miniatura."""
    arq = _arq("pag:" + url + str(tam))
    if os.path.exists(arq):
        return _ler(arq)
    try:
        import requests
        r = requests.get(url, headers=UA, timeout=6, stream=True)
        r.raise_for_status()
        if "html" not in r.headers.get("content-type", "").lower():
            return None
        html = r.raw.read(200_000, decode_content=True).decode(r.encoding or "utf-8", errors="ignore")
        r.close()
        m = re.search(R1, html, re.I) or re.search(R2, html, re.I)
        if not m:
            return None
        png = miniatura(urljoin(url, m.group(1).replace("&amp;", "&")), tam)
        if png:
            _gravar(arq, png)
        return png
    except Exception:
        return None


def tile_png(site, tam=(128, 96)):
    """Quadradinho colorido com a inicial do site (enquanto a imagem não chega)."""
    from PIL import Image, ImageDraw, ImageFont
    h = int(hashlib.sha1((site or "?").encode()).hexdigest()[:6], 16)
    cor = (40 + h % 90, 60 + (h >> 8) % 90, 90 + (h >> 16) % 100)
    img = Image.new("RGB", tam, cor)
    d = ImageDraw.Draw(img)
    letra = (site or "?")[:1].upper()
    try:
        fonte = ImageFont.load_default(size=44)
        d.text((tam[0] / 2, tam[1] / 2), letra, fill=(255, 255, 255), font=fonte, anchor="mm")
    except Exception:
        d.text((tam[0] / 2 - 4, tam[1] / 2 - 6), letra, fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def limpar_cache(max_arquivos=400, dias=30):
    try:
        arqs = [os.path.join(PASTA_CACHE, a) for a in os.listdir(PASTA_CACHE)]
    except OSError:
        return
    arqs.sort(key=lambda a: os.path.getmtime(a))
    velhos = [a for a in arqs if time.time() - os.path.getmtime(a) > dias * 86400]
    excesso = arqs[:max(0, len(arqs) - max_arquivos)]
    for a in set(velhos + excesso):
        try:
            os.remove(a)
        except OSError:
            pass


# ---------------- leitura de página ----------------
def texto_da_pagina(url, cfg, limite=None):
    if bloqueado(url, cfg):
        raise PermissionError("Esse site está nos seus bloqueios.")
    import requests
    from bs4 import BeautifulSoup
    r = requests.get(url, headers=UA, timeout=12)
    r.raise_for_status()
    sopa = BeautifulSoup(r.text, "html.parser")
    titulo = sopa.title.get_text(strip=True) if sopa.title else url
    for tag in sopa(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
        tag.decompose()
    texto = re.sub(r"\s+", " ", sopa.get_text(" ", strip=True))
    return titulo, texto[:(limite or cfg["max_caracteres_pagina"])]
