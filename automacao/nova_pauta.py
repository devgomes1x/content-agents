"""Cria a estrutura de uma nova pauta a partir de projetos/_modelo + pasta animacao (S2)."""
import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHARACTERS = {
    "apresentadora": {
        "body": "medium",
        "head": "round",
        "skin": "skin-medium",
        "hair": {"style": "bun", "color": "coffee"},
        "outfit": {"type": "shirt", "color": "teal", "detail": "yellow"},
        "pants": "navy",
        "shoes": "black",
    }
}

GITIGNORE = "out/\n.collage-cache/\n"


def main():
    ap = argparse.ArgumentParser(description="Nova pauta da agencia")
    ap.add_argument("--slug", required=True, help="ex.: 003-meu-tema")
    ap.add_argument("--titulo", default="", help="titulo da pauta (opcional)")
    ap.add_argument("--root", default=str(ROOT))
    args = ap.parse_args()

    root = Path(args.root).resolve()
    slug = args.slug.strip().strip("/\\")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", slug):
        raise SystemExit("slug invalido: use letras, numeros, _ ou -")
    dest = root / "projetos" / slug
    if dest.exists():
        raise SystemExit(f"pasta ja existe: {dest}")

    modelo = root / "projetos" / "_modelo"
    if modelo.exists():
        shutil.copytree(modelo, dest)
    else:
        dest.mkdir(parents=True)
    (dest / "saidas").mkdir(exist_ok=True)

    titulo = args.titulo or slug.split("-", 1)[-1].replace("-", " ").title()
    brief = dest / "brief.md"
    if not brief.exists():
        brief.write_text(f"# Brief — {titulo}\n\n- Slug: {slug}\n- Objetivo: views da pagina\n- Status: rascunho\n", encoding="utf-8")

    anim = dest / "animacao"
    for sub in ("stills", "scenes", "out", "audio", "sounds", "art"):
        (anim / sub).mkdir(parents=True, exist_ok=True)
    chars = anim / "characters.json"
    if not chars.exists():
        chars.write_text(json.dumps(CHARACTERS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (anim / ".gitignore").write_text(GITIGNORE, encoding="utf-8")

    print("Pauta criada:", dest)
    print("Proximos passos:")
    print(f"  1. Preencher {dest / 'pesquisa.md'} (fatos + fontes) e {brief}")
    print(f"  2. Criar {dest / 'saidas' / 'roteiro.json'} (ver projetos/002-.../saidas/roteiro.json)")
    print(f"  3. python automacao/pipeline_s2.py --project ../projetos/{slug}")


if __name__ == "__main__":
    main()
