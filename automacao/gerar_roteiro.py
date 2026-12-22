import json
import os
from pathlib import Path

SYSTEM = """Você é roteirista do canal Agência de Vídeo IA (voz feminina, próxima, firme, acolhedora).
Linha editorial: mostra os 3 lados da política (esquerda/centro/direita) quando houver disputa; sempre baseada em FATOS.
Público: brasileiros 12-65, trabalhadores. Tema: benefícios ao povo.
Regras: não invente dados; use só fatos do dossiê; se algo for projeção, marque como projeção; sem clickbait enganoso; CTA para a página.
Responda SOMENTE em JSON válido."""

PROMPT = """Crie um roteiro de vídeo curto vertical (30-45s) a partir do dossiê.

Dossiê:
{dossie}

Contexto da marca:
{marca}

Objetivo: gerar views da página. Link da página: {page_url}

Retorne JSON com este formato:
{{
  "titulo": "...",
  "hook": "... (1-2s)",
  "slides": [{{"titulo":"...", "texto":"... (curto, legivel)"}}], 
  "narracao": "texto corrido para voz (30-45s)",
  "legenda": "...",
  "cta": "...",
  "hashtags": ["#..."],
  "hooks_alternativos": ["...","...","..."],
  "fontes_usadas": ["url1"],
  "alertas_factuais": ["..."]
}}
Gere 4-6 slides. Cada slide com no máximo 18 palavras."""


def _read(p):
    return Path(p).read_text(encoding="utf-8-sig") if Path(p).exists() else ""


def gerar_roteiro(dossie_path, marca_path, page_url, provider=None, out_path=None):
    provider = (provider or os.getenv("LLM_PROVIDER", "openai")).lower()
    dossie = _read(dossie_path)
    marca = _read(marca_path)
    prompt = PROMPT.format(dossie=dossie, marca=marca, page_url=page_url)

    if provider == "anthropic":
        from anthropic import Anthropic
        client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
        msg = client.messages.create(
            model=model,
            max_tokens=1800,
            system=SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
        text = msg.content[0].text
    else:
        from openai import OpenAI
        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        resp = client.chat.completions.create(
            model=model,
            temperature=0.4,
            messages=[
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt},
            ],
        )
        text = resp.choices[0].message.content

    start = text.find("{")
    end = text.rfind("}") + 1
    data = json.loads(text[start:end])
    if out_path:
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data
