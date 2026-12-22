"""L3 — Consolida metricas dos projetos e gera feedback para o Oraculo/Trafego.

Le projetos/*/metricas.md (campos simples "chave: valor"), soma tudo e escreve
contexto/relatorio-metricas.md + projetos/_modelo/feedback-oraculo.md.
"""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEYS = ["views", "page_views", "curtidas", "comentarios", "ctr", "cpc", "gasto", "inscritos"]


def parse_md(p):
    txt = p.read_text(encoding="utf-8-sig")
    found = {}
    for k in KEYS:
        m = re.search(rf"(?im)^\s*[-*]?\s*{k}\s*:\s*([0-9.,]+)", txt)
        if m:
            found[k] = float(m.group(1).replace(".", "").replace(",", "."))
    return found


def main():
    ap = argparse.ArgumentParser(description="Consolida métricas e feedback")
    ap.add_argument("--top", type=int, default=5)
    args = ap.parse_args()

    rows = []
    for p in sorted((ROOT / "projetos").glob("*/metricas.md")):
        rows.append((p.parent.name, parse_md(p)))
    totals = {k: sum(d.get(k, 0) for _, d in rows) for k in KEYS}
    lines = ["# Relatório Consolidado de Métricas", "",
             f"- Projetos com métricas: {len(rows)}", ""]
    lines += ["| Projeto | " + " | ".join(KEYS) + " |",
              "|---|---|" + "|".join(["---"] * len(KEYS))]
    for name, d in rows:
        lines.append("| " + name + " | " + " | ".join(str(int(d[k]) if d[k].is_integer() else d[k]) if k in d else "-" for k in KEYS) + " |")
    lines += ["", "## Totais"]
    for k, v in totals.items():
        if v:
            lines.append(f"- {k}: {int(v) if v.is_integer() else round(v, 2)}")
    lines += ["", "## Feedback para o Oráculo / Tráfego",
              "- Priorizar ângulos com maior `page_views / views` (promessa cumprida na página).",
              "- Impulsionar apenas peças com `aprovacao.md = APROVADO` e CTA/UTM válidos.",
              "- Registrar learning em `estrategia.md` da próxima pauta."]
    out = ROOT / "contexto" / "relatorio-metricas.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Relatório:", out, f"({len(rows)} projetos)")
    print("Totais:", {k: v for k, v in totals.items() if v})


if __name__ == "__main__":
    main()
