"""L2 — Orquestrador multi-modelo por etapa.

Monta o prompt com agentes/<agente>/agent.md + checklist + contexto + inputs da pauta,
roteia o modelo conforme config/modelos.yaml, grava a saida no artefato esperado e
registra auditoria em projetos/<pauta>/execucao.jsonl.

Gates: nunca publica; Social Media exige aprovacao.md = APROVADO.
Sem chave de API: use --dry-run (gera o prompt pronto para colar no Claude/ChatGPT/Codex).
"""
import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

try:
    import yaml
except Exception:
    yaml = None

ROOT = Path(__file__).resolve().parents[1]
CONTEXTO = ["guardrails.md", "marca.md", "icp.md", "oferta-pagina.md", "fontes-confiaveis.md"]

INPUTS = {
    "espiao": ["brief.md"],
    "oraculo": ["pesquisa.md", "estrategia.md", "metricas.md"],
    "marca": ["brief.md", "pesquisa.md"],
    "copy-conteudo": ["pesquisa.md", "estrategia.md"],
    "copy-oferta": ["estrategia.md", "saidas/roteiro.md", "saidas/conteudo-base.md"],
    "copy-conversa": ["brief.md", "pesquisa.md"],
    "imagem": ["estrategia.md", "saidas/roteiro.md"],
    "video": ["pesquisa.md", "estrategia.md"],
    "pagina": ["pesquisa.md", "estrategia.md", "saidas/copy.md", "saidas/conteudo-base.md"],
    "social-media": ["saidas/roteiro.md", "saidas/copy.md", "aprovacao.md"],
    "trafego": ["saidas/publicacao.md", "metricas.md"],
    "dev": ["brief.md"],
    "skills": ["brief.md"],
    "revisor": ["pesquisa.md", "estrategia.md", "saidas/roteiro.md", "saidas/copy.md", "saidas/publicacao.md"],
    "arquiteto": ["brief.md", "metricas.md", "config/pipelines.yaml"],
}

OUTPUTS = {
    "espiao": "pesquisa.md",
    "oraculo": "estrategia.md",
    "marca": "saidas/marca-check.md",
    "copy-conteudo": "saidas/conteudo-base.md",
    "copy-oferta": "saidas/copy.md",
    "copy-conversa": "saidas/resposta.md",
    "imagem": "saidas/imagem.md",
    "video": "saidas/roteiro.md",
    "pagina": "saidas/pagina.md",
    "social-media": "saidas/publicacao.md",
    "trafego": "saidas/trafego.md",
    "dev": "saidas/entrega-tecnica.md",
    "skills": "saidas/skill-proposta.md",
    "revisor": "aprovacao.md",
    "arquiteto": "saidas/decisao-arquitetura.md",
}

PIPELINE_A = ["espiao", "oraculo", "copy-conteudo", "video", "imagem",
              "copy-oferta", "revisor", "social-media"]
PIPELINE_D = ["espiao", "oraculo", "copy-conteudo", "video", "arquiteto",
              "imagem", "copy-oferta", "revisor", "social-media"]


def load_yaml(p):
    if yaml is None:
        return {}
    return yaml.safe_load(Path(p).read_text(encoding="utf-8-sig")) or {}


def resolve_project(raw):
    r = Path(raw)
    candidates = [r.resolve(), (ROOT / "automacao" / r).resolve(), (ROOT / r).resolve()]
    return next((c for c in candidates if c.is_dir()), candidates[0])


def provider_for(agent, cfg):
    entry = cfg.get("agentes", {}).get(agent, {})
    order = [entry.get("primario", "claude"), entry.get("fallback", "chatgpt")]
    for label in order:
        if label in ("claude",):
            if os.getenv("ANTHROPIC_API_KEY"):
                return ("anthropic", os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514"), label)
        elif label in ("chatgpt", "codex_or_gpt_code"):
            if os.getenv("OPENAI_API_KEY"):
                model = os.getenv("CODEX_MODEL", "gpt-4o-mini") if label == "codex_or_gpt_code" else os.getenv("OPENAI_MODEL", "gpt-4o-mini")
                return ("openai", model, label)
    return (None, None, entry.get("primario", "claude"))


def read_if(p):
    return p.read_text(encoding="utf-8-sig") if p.exists() else ""


def build_prompt(agent, project):
    agent_dir = ROOT / "agentes" / agent
    contract = read_if(agent_dir / "agent.md")
    checklist = read_if(agent_dir / "checklist.md")
    if not contract:
        raise SystemExit(f"agente desconhecido ou sem agent.md: {agent}")
    ctx = "\n\n".join(f"=== contexto/{f} ===\n{read_if(ROOT / 'contexto' / f)}"
                      for f in CONTEXTO if (ROOT / "contexto" / f).exists())
    inputs = []
    for rel in INPUTS.get(agent, []):
        p = project / rel if rel.startswith("saidas/") or rel in ("brief.md", "pesquisa.md", "estrategia.md", "metricas.md", "aprovacao.md") else ROOT / rel
        if p.exists():
            inputs.append(f"=== {rel} ===\n{read_if(p)}")
    system = (
        "Voce e o mini agente '" + agent + "' da agencia Agencia de Video IA.\n"
        "Siga rigorosamente o contrato e o checklist abaixo. "
        "Nao invente fatos; toda afirmacao factual relevante exige fonte com link e data. "
        "Nao publique nada; apenas produza a saida no formato obrigatorio.\n\n"
        + contract + "\n\n=== checklist ===\n" + checklist
    )
    user = "=== contexto obrigatorio ===\n" + ctx + "\n\n=== inputs da pauta ===\n" + ("\n\n".join(inputs) or "(nenhum arquivo de input encontrado)")
    return system, user


def call_llm(provider, model, system, user):
    if provider == "anthropic":
        import anthropic
        resp = anthropic.Anthropic().messages.create(
            model=model, max_tokens=4096, system=system, messages=[{"role": "user", "content": user}])
        return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    if provider == "openai":
        from openai import OpenAI
        resp = OpenAI().chat.completions.create(
            model=model, messages=[{"role": "system", "content": system},
                                   {"role": "user", "content": user}], temperature=0.3)
        return resp.choices[0].message.content or ""
    raise SystemExit("provedor sem chave configurada; use --dry-run ou preencha .env")


def gate(agent, project):
    if agent == "social-media":
        aprov = read_if(project / "aprovacao.md").upper()
        if "APROVADO" not in aprov or "REPROVADO" in aprov:
            raise SystemExit("BLOQUEADO: Social Media exige aprovacao.md = APROVADO")
    return True


def log_exec(project, record):
    lp = project / "execucao.jsonl"
    with lp.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def run_agent(agent, project, cfg, args):
    gate(agent, project)
    system, user = build_prompt(agent, project)
    prov, model, label = provider_for(agent, cfg)
    if args.model:
        model = args.model
    out_rel = OUTPUTS.get(agent, f"saidas/{agent}.md")
    out_path = project / out_rel
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rec = {"ts": dt.datetime.now().isoformat(timespec="seconds"), "agente": agent,
           "modelo_label": label, "provider": prov, "model": model,
           "output": out_rel, "dry_run": bool(args.dry_run)}

    if args.dry_run or not prov:
        dump = project / "saidas" / f"prompt-{agent}.md"
        dump.parent.mkdir(parents=True, exist_ok=True)
        dump.write_text(f"# Prompt pronto — {agent} ({label})\n\n## SYSTEM\n{system}\n\n## USER\n{user}\n", encoding="utf-8")
        rec["prompt"] = str(dump.relative_to(project))
        log_exec(project, rec)
        print(f"[DRY-RUN] {agent} ({label}) -> prompt: {dump}")
        return rec

    print(f"[{agent}] chamando {prov}/{model} ...")
    text = call_llm(prov, model, system, user)
    out_path.write_text(text.rstrip() + "\n", encoding="utf-8")
    rec["bytes"] = len(text.encode("utf-8"))
    log_exec(project, rec)
    print(f"  saida: {out_path}")
    if agent == "video":
        import re
        m = re.search(r"\{[\s\S]*\}", text)
        if m:
            try:
                data = json.loads(m.group(0))
                (project / "saidas" / "roteiro.json").write_text(
                    json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                print("  roteiro.json extraido")
            except Exception:
                print("  AVISO: JSON do roteiro invalido; revise saidas/roteiro.md")
    return rec


def main():
    ap = argparse.ArgumentParser(description="L2 — orquestrador multi-modelo")
    ap.add_argument("--project", required=True)
    ap.add_argument("--agent", default="", help="executar um agente")
    ap.add_argument("--pipeline", choices=["A", "D"], default="", help="sequencia de agentes")
    ap.add_argument("--dry-run", action="store_true", help="montar prompts sem chamar API")
    ap.add_argument("--model", default="", help="override do modelo")
    ap.add_argument("--from", dest="start_at", default="", help="comecar deste agente")
    ap.add_argument("--to", dest="stop_at", default="", help="terminar neste agente")
    args = ap.parse_args()

    cfg = load_yaml(ROOT / "config" / "modelos.yaml")
    project = resolve_project(args.project)
    if not project.is_dir():
        raise SystemExit(f"pasta da pauta nao encontrada: {project}")
    agents = [args.agent] if args.agent else (PIPELINE_A if args.pipeline == "A" else PIPELINE_D if args.pipeline == "D" else [])
    if not agents:
        ap.print_help()
        return
    if args.start_at and args.start_at in agents:
        agents = agents[agents.index(args.start_at):]
    if args.stop_at and args.stop_at in agents:
        agents = agents[:agents.index(args.stop_at) + 1]
    for a in agents:
        run_agent(a, project, cfg, args)
    print("Concluido. Gates preservados: Revisor + preview + roteiro falado antes de publicar.")


if __name__ == "__main__":
    main()
