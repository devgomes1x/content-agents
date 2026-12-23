"""L2 — Orquestrador multi-modelo por etapa (com ferramentas e loop de revisao).

Monta o prompt com agentes/<agente>/agent.md + checklist + contexto + inputs da pauta,
roteia o modelo conforme config/modelos.yaml, grava a saida no artefato esperado e
registra auditoria em projetos/<pauta>/execucao.jsonl.

Recursos:
- Espiao com busca web real (pesquisa_web.py: Tavily -> OpenAI web_search -> DuckDuckGo).
- Revisor com cross-check de modelo (provedor diferente do gerador, salvo --allow-same-model).
- Loop REPROVADO -> agente responsavel -> Revisor (ate --max-retries).
- 15 agentes disponiveis (pipelines A, D, FULL ou --agent).
- Gates: nunca publica; Social Media exige aprovacao.md = APROVADO.
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from gate import CARIMBO, carimbar, status_revisao, verificar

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
    "revisor": ["pesquisa.md", "estrategia.md", "saidas/roteiro.md", "saidas/roteiro.json",
                "saidas/roteiro-falado.md", "saidas/storyboard.json", "saidas/conteudo-base.md",
                "saidas/copy.md", "saidas/publicacao.md"],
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
PIPELINE_FULL = ["espiao", "oraculo", "marca", "copy-conteudo", "video", "arquiteto",
                 "imagem", "copy-oferta", "pagina", "dev", "revisor", "social-media",
                 "copy-conversa", "trafego", "skills"]


def load_yaml(p):
    if yaml is None:
        return {}
    return yaml.safe_load(Path(p).read_text(encoding="utf-8-sig")) or {}


def resolve_project(raw):
    r = Path(raw)
    candidates = [r.resolve(), (ROOT / "automacao" / r).resolve(), (ROOT / r).resolve(),
                  (ROOT / "examples" / r.name).resolve(), (ROOT / r.name).resolve()]
    return next((c for c in candidates if c.is_dir()), candidates[0])


CLAUDE_CLI = shutil.which("claude")


def provider_for(agent, cfg, avoid_provider=None, backend="auto", is_revisor=False):
    entry = cfg.get("agentes", {}).get(agent, {})
    if backend == "claude-cli" and CLAUDE_CLI:
        model = os.getenv("CLAUDE_REVIEW_MODEL", "opus") if is_revisor else os.getenv("CLAUDE_MODEL", "sonnet")
        return ("claude-cli", model, "claude")
    order = [entry.get("primario", "claude"), entry.get("fallback", "chatgpt")]
    if avoid_provider:
        order.sort(key=lambda lbl: 0 if _label_provider(lbl, backend)[0] not in (None, avoid_provider) else 1)
    for label in order:
        prov, model = _label_provider(label, backend)
        if prov:
            return (prov, model, label)
    # fallback: Claude Code CLI com a conta logada (sem ANTHROPIC_API_KEY)
    if backend in ("auto", "claude-cli") and CLAUDE_CLI:
        model = os.getenv("CLAUDE_REVIEW_MODEL", "opus") if is_revisor else os.getenv("CLAUDE_MODEL", "sonnet")
        return ("claude-cli", model, "claude")
    return (None, None, entry.get("primario", "claude"))


def _label_provider(label, backend="auto"):
    if label in ("claude",):
        if backend in ("auto", "anthropic") and os.getenv("ANTHROPIC_API_KEY"):
            return ("anthropic", os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514"))
    elif label in ("chatgpt", "codex_or_gpt_code"):
        if backend in ("auto", "openai") and os.getenv("OPENAI_API_KEY"):
            model = os.getenv("CODEX_MODEL", "gpt-4o-mini") if label == "codex_or_gpt_code" else os.getenv("OPENAI_MODEL", "gpt-4o-mini")
            return ("openai", model)
    return (None, None)


def read_if(p):
    return p.read_text(encoding="utf-8-sig") if p.exists() else ""


def build_prompt(agent, project, extra_input=""):
    agent_dir = ROOT / "agentes" / agent
    contract = read_if(agent_dir / "agent.md")
    checklist = read_if(agent_dir / "checklist.md")
    if not contract:
        raise SystemExit(f"agente desconhecido ou sem agent.md: {agent}")
    ctx = "\n\n".join(f"=== contexto/{f} ===\n{read_if(ROOT / 'contexto' / f)}"
                      for f in CONTEXTO if (ROOT / "contexto" / f).exists())
    inputs = []
    for rel in INPUTS.get(agent, []):
        p = project / rel if rel.startswith("saidas/") or rel in (
            "brief.md", "pesquisa.md", "estrategia.md", "metricas.md", "aprovacao.md") else ROOT / rel
        if p.exists():
            inputs.append(f"=== {rel} ===\n{read_if(p)}")
    if extra_input:
        inputs.append("=== retorno do Revisor (corrigir antes de reenviar) ===\n" + extra_input)
    system = (
        "Voce e o mini agente '" + agent + "' da agencia Agencia de Video IA.\n"
        "Siga rigorosamente o contrato e o checklist abaixo. "
        "Nao invente fatos; toda afirmacao factual relevante exige fonte com link e data. "
        "Nao publique nada; apenas produza a saida no formato obrigatorio.\n\n"
        + contract + "\n\n=== checklist ===\n" + checklist
    )
    user = "=== contexto obrigatorio ===\n" + ctx + "\n\n=== inputs da pauta ===\n" + ("\n\n".join(inputs) or "(nenhum arquivo de input encontrado)")
    return system, user


def call_llm(provider, model, system, user, agent=None):
    if provider == "claude-cli":
        # Usa a conta Claude logada no Claude Code (sem ANTHROPIC_API_KEY)
        from gerar_agentes_claude import build as build_agents
        agents_file = build_agents()
        cmd = [CLAUDE_CLI, "-p", "--tools", "", "--model", model or "sonnet",
               "--output-format", "text", "--agents", str(agents_file)]
        if agent:
            cmd += ["--agent", agent]
        proc = subprocess.run(cmd, input=user, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            raise RuntimeError("claude -p falhou: " + (proc.stderr or proc.stdout or "")[-1500:])
        return (proc.stdout or "").strip()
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


def generator_info(project):
    """Devolve (provider, model) do ultimo agente gerador registrado."""
    lp = project / "execucao.jsonl"
    if not lp.exists():
        return (None, None)
    for line in reversed(lp.read_text(encoding="utf-8").splitlines()):
        try:
            rec = json.loads(line)
            if rec.get("agente") not in ("revisor", "social-media") and rec.get("provider"):
                return (rec["provider"], rec.get("model"))
        except Exception:
            continue
    return (None, None)


def generator_provider(project):
    return generator_info(project)[0]


def gate(agent, project, cfg, args):
    if agent == "social-media":
        verificar(project)
    if agent == "revisor" and not args.dry_run:
        gen_prov, gen_model = generator_info(project)
        prov, model, _ = provider_for("revisor", cfg, avoid_provider=gen_prov,
                                      backend=args.backend, is_revisor=True)
        # Cross-check: provedor diferente OU modelo diferente do gerador
        same = (prov == gen_prov and model == gen_model)
        if gen_prov and not args.allow_same_model and (same or not prov):
            raise SystemExit(
                "BLOQUEADO: Revisor exige MODELO/PROVEDOR DIFERENTE do gerador (" + str(gen_prov) + "/" + str(gen_model) + "). "
                "Use --backend claude-cli (gerador sonnet, revisor opus), configure duas chaves, "
                "ou use --allow-same-model (registrado como aviso no log).")
    return True


def log_exec(project, record):
    lp = project / "execucao.jsonl"
    with lp.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def extrair_roteiro(text):
    """Le o bloco JSON do agente Video; interrompe se nao houver roteiro valido."""
    bloco = re.search(r"```json\s*(\{[\s\S]*?\})\s*```", text) or re.search(r"(\{[\s\S]*\})", text)
    try:
        data = json.loads(bloco.group(1)) if bloco else None
    except ValueError:
        data = None
    if not isinstance(data, dict) or not data.get("slides"):
        raise SystemExit("BLOQUEADO: o agente Video nao devolveu um JSON com 'slides'. "
                         "Veja saidas/roteiro.md e rode o agente de novo.")
    return data


def run_agent(agent, project, cfg, args, extra_input=""):
    gate(agent, project, cfg, args)
    web_text = ""
    if agent == "espiao" and args.web_search:
        from pesquisa_web import buscar, formatar
        pergunta = read_if(project / "brief.md").strip() or project.name
        resultados, provider, aviso = buscar(pergunta)
        web_text = "\n\n" + formatar(resultados, provider, aviso)
        print(f"  [web_search] {provider}: {len(resultados)} fonte(s)")

    system, user = build_prompt(agent, project, extra_input=extra_input)
    if web_text:
        user += web_text
    gen_prov, gen_model = generator_info(project)
    avoid = gen_prov if agent == "revisor" else None
    prov, model, label = provider_for(agent, cfg, avoid_provider=avoid,
                                      backend=args.backend, is_revisor=(agent == "revisor"))
    if args.model:
        model = args.model
    out_rel = OUTPUTS.get(agent, f"saidas/{agent}.md")
    out_path = project / out_rel
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rec = {"ts": dt.datetime.now().isoformat(timespec="seconds"), "agente": agent,
           "modelo_label": label, "provider": prov, "model": model,
           "output": out_rel, "dry_run": bool(args.dry_run)}
    if agent == "revisor" and prov and gen_prov and prov == gen_prov and model == gen_model:
        rec["cross_check"] = "MESMO_MODELO (aviso: --allow-same-model)"
    elif agent == "revisor":
        rec["cross_check"] = "modelo_diferente" if gen_prov else "sem_gerador_registrado"

    if args.dry_run or not prov:
        dump = project / "saidas" / f"prompt-{agent}.md"
        dump.parent.mkdir(parents=True, exist_ok=True)
        dump.write_text(f"# Prompt pronto — {agent} ({label})\n\n## SYSTEM\n{system}\n\n## USER\n{user}\n", encoding="utf-8")
        rec["prompt"] = str(dump.relative_to(project))
        log_exec(project, rec)
        print(f"[DRY-RUN] {agent} ({label}) -> prompt: {dump}")
        return rec

    print(f"[{agent}] chamando {prov}/{model} ...")
    text = call_llm(prov, model, system, user, agent=agent)
    out_path.write_text(text.rstrip() + "\n", encoding="utf-8")
    rec["bytes"] = len(text.encode("utf-8"))
    log_exec(project, rec)
    print(f"  saida: {out_path}")
    if agent == "video":
        data = extrair_roteiro(text)
        (project / "saidas" / "roteiro.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("  roteiro.json extraido")
    if agent == "revisor":
        if status_revisao(text) == "APROVADO":
            carimbar(project)
        else:
            (project / CARIMBO).unlink(missing_ok=True)
    return rec


def parse_revisor(project):
    """Devolve (aprovado, agente_responsavel, feedback)."""
    txt = read_if(project / "aprovacao.md")
    status = status_revisao(txt)
    if status == "REPROVADO" or (status is None and txt.strip()):
        m = re.search(r"(?im)^\s*[-*]?\s*respons[aá]vel\s*:\s*([a-z-]+)", txt)
        responsavel = m.group(1).strip().lower() if m else ""
        if responsavel not in OUTPUTS:
            for cand in ("copy-oferta", "video", "imagem", "copy-conteudo", "espiao", "pagina", "arquiteto", "revisor"):
                if cand in txt.lower():
                    responsavel = cand
                    break
        return False, responsavel or "video", txt
    return status == "APROVADO", "", txt


def main():
    ap = argparse.ArgumentParser(description="L2 — orquestrador multi-modelo com web_search e loop de revisao")
    ap.add_argument("--project", required=True)
    ap.add_argument("--agent", default="", help="executar um agente (15 disponiveis)")
    ap.add_argument("--pipeline", choices=["A", "D", "FULL"], default="", help="sequencia de agentes")
    ap.add_argument("--dry-run", action="store_true", help="montar prompts sem chamar API")
    ap.add_argument("--web-search", action="store_true", help="ligar busca web real no Espiao")
    ap.add_argument("--max-retries", type=int, default=2, help="tentativas de correcao apos REPROVADO")
    ap.add_argument("--allow-same-model", action="store_true", help="permitir Revisor no mesmo modelo (aviso no log)")
    ap.add_argument("--backend", choices=["auto", "claude-cli", "anthropic", "openai"], default=os.getenv("LLM_BACKEND", "auto"),
                    help="claude-cli usa a conta Claude logada (sem API key)")
    ap.add_argument("--model", default="", help="override do modelo")
    ap.add_argument("--from", dest="start_at", default="", help="comecar deste agente")
    ap.add_argument("--to", dest="stop_at", default="", help="terminar neste agente")
    args = ap.parse_args()

    cfg = load_yaml(ROOT / "config" / "modelos.yaml")
    project = resolve_project(args.project)
    if not project.is_dir():
        raise SystemExit(f"pasta da pauta nao encontrada: {project}")
    agents = [args.agent] if args.agent else (
        PIPELINE_A if args.pipeline == "A" else PIPELINE_FULL if args.pipeline == "FULL" else
        PIPELINE_D if args.pipeline == "D" else [])
    if not agents:
        ap.print_help()
        return
    if args.start_at and args.start_at in agents:
        agents = agents[agents.index(args.start_at):]
    if args.stop_at and args.stop_at in agents:
        agents = agents[:agents.index(args.stop_at) + 1]

    pos = 0
    while pos < len(agents):
        a = agents[pos]
        run_agent(a, project, cfg, args)
        if a == "revisor" and not args.dry_run:
            aprovado, responsavel, feedback = parse_revisor(project)
            retries = 0
            while not aprovado and retries < args.max_retries and responsavel != "revisor":
                print(f"  [revisao] REPROVADO -> reenviando para '{responsavel}' (tentativa {retries+1}/{args.max_retries})")
                run_agent(responsavel, project, cfg, args, extra_input=feedback)
                run_agent("revisor", project, cfg, args)
                aprovado, responsavel, feedback = parse_revisor(project)
                retries += 1
            if not aprovado:
                print("BLOQUEADO: Revisor nao aprovou apos", retries, "correcoes. Intervencao humana necessaria.")
                return
            print("  [revisao] APROVADO")
        pos += 1
    print("Concluido. Gates preservados: Revisor + preview + roteiro falado antes de publicar.")


if __name__ == "__main__":
    main()
