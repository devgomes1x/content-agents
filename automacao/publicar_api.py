"""Adaptador de publicação para a API de redes sociais (a reimplementar).

Nunca publica sem aprovacao.md = APROVADO.
- --dry-run: gera saidas/pacote-publicacao.json (payload + contrato) sem rede.
- Com PUBLISH_API_URL definida: POST JSON autenticado (Bearer) ao endpoint do usuario.
- Sem endpoint: delega para os modulos legados publicar_*.py via pipeline.py.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]


def resolve_project(raw):
    r = Path(raw)
    candidates = [r.resolve(), (ROOT / "automacao" / r).resolve(), (ROOT / r).resolve()]
    return next((c for c in candidates if c.is_dir()), candidates[0])


def check_review(project):
    aprov = project / "aprovacao.md"
    if not aprov.exists():
        raise SystemExit("BLOQUEADO: aprovacao.md nao existe. Rode o Revisor primeiro.")
    txt = aprov.read_text(encoding="utf-8-sig").upper()
    if "REPROVADO" in txt or "APROVADO" not in txt:
        raise SystemExit("BLOQUEADO: aprovacao.md nao esta APROVADO. Corrija antes de publicar.")


def load_json(p):
    return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}


def build_payload(project, plataformas):
    saidas = project / "saidas"
    roteiro = load_json(saidas / "roteiro.json")
    publicacao = (saidas / "publicacao.md").read_text(encoding="utf-8-sig") if (saidas / "publicacao.md").exists() else ""
    video = saidas / "video-animado.mp4"
    if not video.exists():
        video = saidas / "video.mp4"
    titulo = roteiro.get("titulo", project.name)
    legenda = roteiro.get("legenda", "") + "\n\n" + roteiro.get("cta", "")
    if publicacao.strip():
        legenda += "\n\n" + publicacao.strip()
    tags = [h.lstrip("#") for h in roteiro.get("hashtags", [])]
    return {
        "projeto": project.name,
        "criado_em": dt.datetime.now().isoformat(timespec="seconds"),
        "plataformas": plataformas,
        "video_path": str(video) if video.exists() else "",
        "titulo": titulo,
        "legenda": legenda,
        "tags": tags,
        "cta": roteiro.get("cta", ""),
        "page_url": os.getenv("PAGE_URL", ""),
        "utm": {"source": "social", "medium": "video", "campaign": project.name},
        "fontes_usadas": roteiro.get("fontes_usadas", []),
        "aprovacao": "APROVADO",
    }


def main():
    ap = argparse.ArgumentParser(description="Publicação via API (com gate de revisão)")
    ap.add_argument("--project", required=True)
    ap.add_argument("--plataformas", default="youtube,instagram,tiktok")
    ap.add_argument("--endpoint", default=os.getenv("PUBLISH_API_URL", ""))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--manual", action="store_true",
                    help="gera pacote para upload manual (Instagram/TikTok) sem chamada de rede")
    args = ap.parse_args()

    project = resolve_project(args.project)
    check_review(project)
    plataformas = [p.strip().lower() for p in args.plataformas.split(",") if p.strip()]
    payload = build_payload(project, plataformas)
    out = project / "saidas" / "pacote-publicacao.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Pacote de publicação:", out)

    if args.manual:
        manual = project / "saidas" / "pacote-manual.md"
        manual.write_text(
            f"# Upload Manual — {project.name}\n\n"
            f"- **Vídeo:** `{payload['video_path']}`\n"
            f"- **Título:** {payload['titulo']}\n"
            f"- **CTA:** {payload['cta']}\n"
            f"- **Link da página:** {payload['page_url']} (UTM: {payload['utm']['campaign']})\n\n"
            "## Legenda (copiar)\n" + payload["legenda"] + "\n\n"
            "## Hashtags\n" + " ".join("#" + t for t in payload["tags"]) + "\n\n"
            "## Canais manuais\n"
            "- [ ] Instagram Reels — upload manual (sem API)\n"
            "- [ ] TikTok — upload manual (sem API)\n"
            "- [ ] YouTube — `python automacao/pipeline.py --project <pauta> --publicar youtube` (API OAuth)\n",
            encoding="utf-8")
        print("Pacote manual:", manual)
        return

    if args.dry_run or not args.endpoint:
        print("MODO DRY-RUN (nenhuma chamada de rede).")
        if not args.endpoint:
            print("Para publicar de verdade, defina PUBLISH_API_URL no .env ou use pipeline.py --publicar.")
        return

    import requests
    token = os.getenv("PUBLISH_API_TOKEN", "")
    headers = {"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})}
    print("Enviando para", args.endpoint, "...")
    resp = requests.post(args.endpoint, json=payload, headers=headers, timeout=120)
    resp.raise_for_status()
    result = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {"status": resp.status_code, "text": resp.text}
    (project / "saidas" / "publicacao_resultado.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Resultado:", project / "saidas" / "publicacao_resultado.json")


if __name__ == "__main__":
    main()
