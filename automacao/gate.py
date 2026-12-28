"""Trava de publicacao: status estrito e aprovacao presa ao conteudo revisado.

Uso manual, depois de revisar voce mesmo:
    python automacao/gate.py --project ../projetos/<slug> --aprovar
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CARIMBO = "aprovacao.lock.json"
ARQUIVOS = [
    "saidas/roteiro.json", "saidas/roteiro.md", "saidas/roteiro-falado.md",
    "saidas/conteudo-base.md", "saidas/copy.md", "saidas/storyboard.json",
    "saidas/publicacao.md",
    "saidas/video.mp4", "saidas/video-animado.mp4", "saidas/video-com-voz.mp4",
]
# Linha de status inteira: "APROVADO", "- Status: APROVADO", "**Status:** APROVADO".
LINHA = re.compile(
    r"^[ \t]*(?:[-*#]+[ \t]+)?(?:\**status\**[ \t]*:\**[ \t]*)?\**(APROVADO|REPROVADO)\**[ \t]*\.?[ \t]*\r?$",
    re.IGNORECASE | re.MULTILINE,
)


def status_revisao(texto):
    """APROVADO somente se todas as linhas de status disserem APROVADO."""
    achados = {s.upper() for s in LINHA.findall(texto.lstrip("\ufeff"))}
    if "REPROVADO" in achados:
        return "REPROVADO"
    return "APROVADO" if achados == {"APROVADO"} else None


def _hashes(projeto):
    return {rel: hashlib.sha256((projeto / rel).read_bytes()).hexdigest()
            for rel in ARQUIVOS if (projeto / rel).exists()}


def _exigir_status(projeto):
    aprov = projeto / "aprovacao.md"
    if not aprov.exists():
        raise SystemExit("BLOQUEADO: aprovacao.md nao existe. Rode o Revisor primeiro.")
    if status_revisao(aprov.read_text(encoding="utf-8-sig")) != "APROVADO":
        raise SystemExit("BLOQUEADO: aprovacao.md precisa de uma linha 'Status: APROVADO'.")


def carimbar(projeto):
    _exigir_status(projeto)
    (projeto / CARIMBO).write_text(json.dumps(_hashes(projeto), indent=2) + "\n", encoding="utf-8")


def verificar(projeto):
    _exigir_status(projeto)
    carimbo = projeto / CARIMBO
    if not carimbo.exists() or json.loads(carimbo.read_text(encoding="utf-8")) != _hashes(projeto):
        raise SystemExit(
            "BLOQUEADO: o conteudo nao e o mesmo que foi aprovado (ou falta o carimbo). "
            "Rode o Revisor de novo (orquestrador.py --agent revisor) ou, apos revisar, "
            "python automacao/gate.py --project <pauta> --aprovar")


def escolher_video(projeto):
    """Video a publicar: com voz, depois animado, depois o de slides."""
    saidas = projeto / "saidas"
    voz, animado = saidas / "video-com-voz.mp4", saidas / "video-animado.mp4"
    if voz.exists():
        if animado.exists() and animado.stat().st_mtime > voz.stat().st_mtime:
            raise SystemExit("BLOQUEADO: video-com-voz.mp4 e mais antigo que o render. Rode audio_sync.py de novo.")
        return voz
    return animado if animado.exists() else saidas / "video.mp4"


def main():
    ap = argparse.ArgumentParser(description="Trava de aprovacao")
    ap.add_argument("--project", required=True)
    ap.add_argument("--aprovar", action="store_true", help="carimba o conteudo atual (exige Status: APROVADO)")
    args = ap.parse_args()
    raw = Path(args.project)
    candidatos = [raw.resolve(), (ROOT / "automacao" / raw).resolve(), (ROOT / raw).resolve()]
    projeto = next((c for c in candidatos if c.is_dir()), candidatos[0])
    if args.aprovar:
        carimbar(projeto)
        print("Conteudo atual carimbado como aprovado.")
    else:
        verificar(projeto)
        print("Aprovacao valida para o conteudo atual.")


if __name__ == "__main__":
    main()
