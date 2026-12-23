"""Gera .claude/agents.json com os 15 mini agentes como custom agents do Claude Code.

Cada entrada usa agentes/<nome>/agent.md + checklist.md + contexto base como system prompt,
para que `claude -p --agents .claude/agents.json --agent <nome>` ative aquele mini agente
com sua identidade, contrato e guardrails.
"""
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTEXTO = ["guardrails.md", "marca.md", "icp.md", "oferta-pagina.md", "fontes-confiaveis.md"]


def read(p):
    return p.read_text(encoding="utf-8-sig") if p.exists() else ""


def build():
    ctx = "\n\n".join(f"=== contexto/{f} ===\n{read(ROOT / 'contexto' / f)}"
                      for f in CONTEXTO if (ROOT / "contexto" / f).exists())
    agentes = {}
    for d in sorted((ROOT / "agentes").iterdir()):
        if not d.is_dir() or d.name.startswith("_"):
            continue
        contract = read(d / "agent.md")
        checklist = read(d / "checklist.md")
        if not contract:
            continue
        linhas = [l.strip() for l in contract.splitlines() if l.strip().startswith(("## Miss", "## Missão"))]
        missao = ""
        if linhas:
            idx = contract.splitlines().index(linhas[0])
            for l in contract.splitlines()[idx + 1:]:
                if l.strip():
                    missao = l.strip().lstrip("- ").strip()
                    break
        prompt = (
            "Voce e o mini agente '" + d.name + "' da Agencia de Video IA.\n"
            "Siga rigorosamente o contrato e o checklist. Nao invente fatos; toda afirmacao "
            "factual relevante exige fonte com link e data. Nao publique nada; produza apenas "
            "a saida no formato obrigatorio.\n\n"
            + contract + "\n\n=== checklist ===\n" + checklist + "\n\n=== contexto ===\n" + ctx
        )
        agentes[d.name] = {
            "description": missao[:180] or f"Mini agente {d.name}",
            "prompt": prompt,
        }
    out = ROOT / ".claude" / "agents.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(agentes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"agents.json gerado: {len(agentes)} mini agentes -> {out}")
    return out


if __name__ == "__main__":
    build()
