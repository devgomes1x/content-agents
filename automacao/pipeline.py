import argparse, json, os, sys
from pathlib import Path
import yaml

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass  # modo sem API/sem .env
from gerar_roteiro import gerar_roteiro
from gerar_video import render_video


def load_cfg(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def check_review(project_dir, cfg):
    if not cfg.get("safety", {}).get("require_review", True):
        return True
    aprov = project_dir / "aprovacao.md"
    if not aprov.exists():
        print("BLOQUEADO: aprovacao.md nao existe. Rode o Revisor primeiro.")
        return False
    txt = aprov.read_text(encoding="utf-8-sig").upper()
    if "REPROVADO" in txt:
        print("BLOQUEADO: aprovacao.md esta REPROVADO. Corrija antes de publicar.")
        return False
    if "APROVADO" not in txt:
        print("BLOQUEADO: aprovacao.md sem APROVADO. Revisor precisa aprovar.")
        return False
    return True


def main():
    ap = argparse.ArgumentParser(description="Agencia de Video IA - pipeline video + publicacao")
    ap.add_argument("--project", required=True, help="pasta do projeto")
    ap.add_argument("--config", default=str(Path(__file__).parent / "config.yaml"))
    ap.add_argument("--gerar-roteiro", action="store_true")
    ap.add_argument("--render-video", action="store_true")
    ap.add_argument("--publicar", default="", help="youtube,instagram,tiktok")
    ap.add_argument("--page-url", default=os.getenv("PAGE_URL", "[PREENCHER_URL]"))
    ap.add_argument("--provider", default=os.getenv("LLM_PROVIDER", "openai"))
    ap.add_argument("--no-audio", action="store_true")
    args = ap.parse_args()

    cfg = load_cfg(args.config)
    project = Path(args.project).resolve()
    saidas = project / "saidas"
    saidas.mkdir(parents=True, exist_ok=True)
    dossie = project / "pesquisa.md"
    marca = project.parents[2] / "contexto" / "marca.md"
    roteiro_json = saidas / "roteiro.json"
    video_mp4 = saidas / "video.mp4"

    if args.gerar_roteiro:
        if not os.getenv("OPENAI_API_KEY") and not os.getenv("ANTHROPIC_API_KEY"):
            print("ERRO: defina OPENAI_API_KEY ou ANTHROPIC_API_KEY no .env")
            sys.exit(1)
        print("Gerando roteiro via", args.provider, "...")
        data = gerar_roteiro(dossie, marca, args.page_url, provider=args.provider, out_path=roteiro_json)
        md = [f"# Roteiro gerado\n\n## Titulo\n{data.get('titulo','')}\n\n## Hook\n{data.get('hook','')}\n\n## Narracao\n{data.get('narracao','')}\n\n## Legenda\n{data.get('legenda','')}\n\n## CTA\n{data.get('cta','')}\n\n## Fontes\n"]
        for f in data.get("fontes_usadas", []):
            md.append(f"- {f}")
        (saidas / "roteiro_gerado.md").write_text("\n".join(md), encoding="utf-8")
        print("OK roteiro:", roteiro_json)

    if args.render_video:
        if not roteiro_json.exists():
            print("ERRO: roteiro.json nao existe. Rode com --gerar-roteiro antes (ou crie o JSON).")
            sys.exit(1)
        print("Renderizando video...")
        render_video(str(roteiro_json), str(video_mp4), cfg, make_audio=not args.no_audio)

    if args.publicar:
        if not check_review(project, cfg):
            sys.exit(2)
        if not video_mp4.exists():
            print("ERRO: video.mp4 nao existe. Rode --render-video.")
            sys.exit(1)
        roteiro = json.loads(roteiro_json.read_text(encoding="utf-8")) if roteiro_json.exists() else {}
        titulo = roteiro.get("titulo", "Agencia de Video IA")
        legenda = roteiro.get("legenda", "") + "\n\n" + roteiro.get("cta", "")
        tags = [h.replace("#", "") for h in roteiro.get("hashtags", [])]
        resultados = []
        for plat in [p.strip().lower() for p in args.publicar.split(",") if p.strip()]:
            print(f"Publicando em {plat}...")
            if plat == "youtube":
                from publicar_youtube import publicar
                resultados.append(publicar(str(video_mp4), titulo, legenda, tags=tags))
            elif plat == "instagram":
                from publicar_instagram import publicar
                base = os.getenv("IG_PUBLIC_VIDEO_URL_BASE", "").rstrip("/")
                if not base:
                    print("ERRO: Instagram requer IG_PUBLIC_VIDEO_URL_BASE (URL publica do MP4).")
                    continue
                video_url = base + "/" + video_mp4.name
                resultados.append(publicar(video_url, legenda))
            elif plat == "tiktok":
                from publicar_tiktok import publicar
                resultados.append(publicar(str(video_mp4), titulo))
            else:
                print("Plataforma desconhecida:", plat)
        (saidas / "publicacao_resultado.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Resultados salvos em", saidas / "publicacao_resultado.json")

    if not (args.gerar_roteiro or args.render_video or args.publicar):
        ap.print_help()

if __name__ == "__main__":
    main()
