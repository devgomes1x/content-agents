"""Ferramenta de busca web para o agente Espiao.

Ordem: Tavily (TAVILY_API_KEY) -> OpenAI web_search_preview (OPENAI_API_KEY) -> DuckDuckGo HTML (gratuito, sem chave).
Nunca inventa fonte: se nao encontrar, devolve lista vazia e o chamador registra lacuna.
"""
import os
import re
from html import unescape

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass


def _tavily(pergunta, limite):
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        return None
    import requests
    r = requests.post("https://api.tavily.com/search",
                      json={"api_key": key, "query": pergunta, "max_results": limite,
                            "search_depth": "basic"}, timeout=30)
    r.raise_for_status()
    return [{"titulo": d.get("title", ""), "url": d.get("url", ""),
             "snippet": d.get("content", ""), "fonte": "tavily"}
            for d in r.json().get("results", []) if d.get("url")]


def _openai_web(pergunta, limite):
    if not os.getenv("OPENAI_API_KEY"):
        return None
    from openai import OpenAI
    resp = OpenAI().responses.create(
        model=os.getenv("OPENAI_WEB_MODEL", "gpt-4o-mini"),
        tools=[{"type": "web_search_preview"}],
        input=f"Pesquise na web e devolva ate {limite} fontes com titulo, URL, data e trecho sobre: {pergunta}")
    texto = (resp.output_text or "").strip()
    links = {a.url: a.title for item in resp.output if item.type == "message"
             for parte in item.content for a in (getattr(parte, "annotations", None) or [])
             if a.type == "url_citation"}
    resumo = [{"titulo": "resumo OpenAI web_search", "url": "", "snippet": texto, "fonte": "openai_web_search"}]
    return resumo + [{"titulo": t or u, "url": u, "snippet": "", "fonte": "openai_web_search"}
                     for u, t in links.items()] if texto else []


def _duckduckgo(pergunta, limite):
    import requests
    r = requests.get("https://html.duckduckgo.com/html/",
                     params={"q": pergunta},
                     headers={"User-Agent": "Mozilla/5.0 (compatible; content-agents/1.0)"},
                     timeout=25)
    r.raise_for_status()
    html = r.content.decode("utf-8", errors="replace")
    results = []
    for m in re.finditer(
        r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>'
        r'(?:[\s\S]*?<a[^>]*class="result__snippet"[^>]*>(.*?)</a>)?',
        html, re.S):
        url = unescape(m.group(1))
        if "uddg=" in url:
            from urllib.parse import parse_qs, urlparse
            q = parse_qs(urlparse(url).query).get("uddg", [])
            if q:
                url = q[0]
        titulo = re.sub(r"<[^>]+>", "", unescape(m.group(2))).strip()
        snippet = re.sub(r"<[^>]+>", "", unescape(m.group(3) or "")).strip()
        if url.startswith("http") and titulo:
            results.append({"titulo": titulo, "url": url, "snippet": snippet, "fonte": "duckduckgo"})
        if len(results) >= limite:
            break
    return results


def buscar(pergunta, limite=5):
    """Tenta os providers em ordem; devolve (resultados, provider_usado, aviso)."""
    erros = []
    for nome, fn in (("tavily", _tavily), ("openai_web_search", _openai_web), ("duckduckgo", _duckduckgo)):
        try:
            res = fn(pergunta, limite)
            if res is None:
                continue
            if res:
                return res, nome, ""
            erros.append(f"{nome}: sem resultados")
        except Exception as e:
            erros.append(f"{nome}: {type(e).__name__}")
    return [], "nenhum", "; ".join(erros)


def formatar(resultados, provider, aviso=""):
    if not resultados:
        return "=== busca web ===\nNenhum resultado confiavel obtido (" + (aviso or "sem provider") + "). Declare a lacuna no dossie; NAO invente fontes."
    linhas = [f"=== busca web ({provider}) ===",
              "Use apenas estas fontes verificaveis; registre data de acesso e confirme o trecho antes de citar."]
    for i, r in enumerate(resultados, 1):
        linhas.append(f"{i}. {r['titulo']}\n   URL: {r['url']}\n   Trecho: {r['snippet'][:6000 if r.get('fonte') == 'openai_web_search' else 300]}")
    if aviso:
        linhas.append(f"Aviso: {aviso}")
    return "\n".join(linhas)
