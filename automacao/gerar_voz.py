"""Geração opcional da voz a partir de saidas/roteiro-falado.md e sincronização.

Nao gera voz sem chave configurada. --dry-run grava o texto exato e o plano de voz.
Apos gerar animacao/audio/voice.mp3, chama audio_sync.py para limpar e sincronizar.
"""
import argparse
import os
import re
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
    return next((c for c in candidates if (c / "saidas" / "roteiro-falado.md").exists()), candidates[0])


def extract_spoken(md):
    m = re.search(r"### Versão corrida[^\n]*\n>\s*(.+)", md)
    if m:
        return m.group(1).strip()
    raise SystemExit("roteiro-falado.md sem 'Versão corrida'")


def main():
    ap = argparse.ArgumentParser(description="Voz externa + sincronização")
    ap.add_argument("--project", required=True)
    ap.add_argument("--provider", choices=["openai", "elevenlabs"], default="openai")
    ap.add_argument("--voice", default=os.getenv("OPENAI_TTS_VOICE", "alloy"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-sync", action="store_true")
    args = ap.parse_args()

    project = resolve_project(args.project)
    spoken = extract_spoken((project / "saidas" / "roteiro-falado.md").read_text(encoding="utf-8-sig"))
    audio = project / "animacao" / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    (audio / "fala.txt").write_text(spoken + "\n", encoding="utf-8")
    print("Texto exato a falar:", audio / "fala.txt", f"({len(spoken.split())} palavras)")

    plan = [
        "# Plano de Voz",
        f"- Provedor: {args.provider}",
        f"- Voz: {args.voice} (identidade Agência de Vídeo IA: feminina, próxima, firme)",
        f"- Texto: `animacao/audio/fala.txt` ({len(spoken.split())} palavras)",
        "- Saida: `animacao/audio/voice.mp3`",
        "- Depois: `python automacao/audio_sync.py --project <pauta> --voice animacao/audio/voice.mp3`",
    ]
    (audio / "plano-voz.md").write_text("\n".join(plan) + "\n", encoding="utf-8")

    if args.dry_run:
        print("MODO DRY-RUN: plano em", audio / "plano-voz.md")
        return

    if args.provider == "openai":
        if not os.getenv("OPENAI_API_KEY"):
            raise SystemExit("OPENAI_API_KEY nao definida; use --dry-run ou preencha .env")
        from openai import OpenAI
        resp = OpenAI().audio.speech.create(
            model=os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts"),
            voice=args.voice, input=spoken)
        out = audio / "voice.mp3"
        out.write_bytes(resp.read())
    else:
        key = os.getenv("ELEVENLABS_API_KEY")
        vid = os.getenv("ELEVENLABS_VOICE_ID")
        if not key or not vid:
            raise SystemExit("ELEVENLABS_API_KEY / ELEVENLABS_VOICE_ID nao definidas")
        import requests
        resp = requests.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{vid}",
            headers={"xi-api-key": key, "Content-Type": "application/json"},
            json={"text": spoken, "model_id": "eleven_multilingual_v2"}, timeout=120)
        resp.raise_for_status()
        out = audio / "voice.mp3"
        out.write_bytes(resp.content)
    print("Voz gerada:", out)
    if not args.no_sync:
        import subprocess
        subprocess.run(["python", str(ROOT / "automacao" / "audio_sync.py"),
                        "--project", str(project), "--voice", "animacao/audio/voice.mp3"], check=True)


if __name__ == "__main__":
    main()
