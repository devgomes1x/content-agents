"""Prepara o áudio limpo e o plano de sincronização do vídeo S2.

O vídeo de teste sai sem voz (SFX de papel removíveis). Aqui:
1. gera scene.clean.mjs com sound.effects=0 (ou baixo, --keep-sfx) e narration opcional;
2. gera saidas/plano-sincronizacao.md (falas por cena + cues do collage);
3. se --voice for passado: normaliza a voz (~ -14 LUFS), remove o áudio do MP4 final
   e mixa saidas/video-com-voz.mp4.
"""
import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path


def run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError("falhou: " + " ".join(map(str, cmd)) + "\n" + (proc.stderr or ""))
    return (proc.stdout or "") + (proc.stderr or "")


def inject_sound(scene_src, sound_obj):
    txt = scene_src.read_text(encoding="utf-8")
    block = "  sound: " + json.dumps(sound_obj, ensure_ascii=False) + ",\n"
    if re.search(r"^\s*sound\s*:", txt, flags=re.M):
        txt = re.sub(r"^\s*sound\s*:\s*\{[^}]*\},?\s*\n", block, txt, count=1, flags=re.M)
    else:
        txt = re.sub(r"(export default\s*\{\n)", r"\1" + block, txt, count=1)
    return txt


def probe_duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=nk=1:nw=1", str(path)])
    try:
        return float(out.strip().splitlines()[0])
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description="Áudio limpo + sincronização S2")
    ap.add_argument("--project", required=True)
    ap.add_argument("--voice", default="", help="arquivo voice.mp3/wav já gravado ou gerado (opcional)")
    ap.add_argument("--keep-sfx", action="store_true", help="mantém SFX discretos (effects=0.2, sem 'letter')")
    ap.add_argument("--no-mux", action="store_true", help="gera só cena limpa + plano, sem mixar MP4")
    args = ap.parse_args()

    root = Path(__file__).resolve().parents[1]
    raw = Path(args.project)
    candidates = [raw.resolve(), (root / "automacao" / raw).resolve(), (root / raw).resolve()]
    project = next((c for c in candidates if (c / "saidas" / "storyboard.json").exists()), candidates[0])
    slug = project.name
    sb_path = project / "saidas" / "storyboard.json"
    if not sb_path.exists():
        raise SystemExit(f"storyboard.json nao encontrado: {sb_path}")
    sb = json.loads(sb_path.read_text(encoding="utf-8-sig"))
    falas = sb.get("roteiro_falado", {}).get("cenas", [])
    cues_path = project / "animacao" / "out" / f"{slug}-cues.json"
    cues = json.loads(cues_path.read_text(encoding="utf-8-sig")) if cues_path.exists() else {}
    total_s = sb.get("meta", {}).get("duracao_alvo_s", 0)

    style = sb.get("meta", {}).get("estilo", "collage")
    if style == "cartoon":
        scene = project / "animacao" / "cartoon" / f"{slug}.json"
        clean_scene = scene.parent / f"{slug}.clean.json"
    else:
        scene = project / "animacao" / "scenes" / slug / "scene.mjs"
        clean_scene = scene.parent / "scene.clean.mjs"
    sound = {"effects": 0.2, "mute": ["letter"]} if args.keep_sfx else {"effects": 0, "builtin": False}
    voice_rel = ""
    if args.voice:
        vp = Path(args.voice)
        if not vp.is_absolute():
            vp = project / "animacao" / vp
        if not vp.exists():
            raise SystemExit(f"arquivo de voz nao encontrado: {vp}")
        audio_dir = project / "animacao" / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        norm = audio_dir / "voice-norm.wav"
        print("Normalizando voz (~ -14 LUFS):", norm)
        run(["ffmpeg", "-y", "-i", str(vp), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
             "-ar", "48000", str(norm)])
        shutil.copy2(norm, audio_dir / "voice.mp3") if norm.suffix.lower() == ".mp3" else None
        voice_rel = "audio/voice-norm.wav"
        sound["narration"] = voice_rel
    if style == "cartoon":
        data = json.loads(scene.read_text(encoding="utf-8"))
        data["sound"] = sound
        clean_scene.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        clean_scene.write_text(inject_sound(scene, sound), encoding="utf-8")
    print("Cena limpa:", clean_scene, json.dumps(sound, ensure_ascii=False))

    # Plano de sincronizacao
    kind_counts = {}
    for c in cues.get("cues", []):
        kind_counts[c.get("kind", "?")] = kind_counts.get(c.get("kind", "?"), 0) + 1
    lines = [
        f"# Plano de Sincronização de Áudio — {slug}",
        "",
        f"- Vídeo: {total_s}s · Cues de evento: {len(cues.get('cues', []))}",
        f"- Cena limpa (sem ruídos de fundo): `{clean_scene.relative_to(project)}`",
        "- Voz: arquivo externo limpo, normalizado a -14 LUFS, sincronizado pelos tempos abaixo.",
        "",
        "## Falas e tempos",
        "| Cena | Início | Fim | Fala |",
        "|---|---|---|---|",
    ]
    for c in falas:
        lines.append(f"| {c['id']} | {c['inicio_s']:.2f}s | {c['fim_s']:.2f}s | {c['fala']} |")
    lines += ["", "## Eventos do vídeo (cues)", ", ".join(f"{k}: {v}" for k, v in sorted(kind_counts.items()))]
    lines += ["", "Arquivo completo: `animacao/out/" + f"{slug}-cues.json`"]
    if voice_rel:
        vd = probe_duration(project / "animacao" / voice_rel)
        if vd is not None:
            diff = abs(vd - total_s)
            lines += ["", f"- Duração da voz normalizada: {vd:.2f}s (diferença vs vídeo: {diff:.2f}s)"]
            if diff > 1.5:
                lines += ["- **ATENÇÃO:** ajuste a fala ou o tempo das cenas antes de mixar."]
    plano = project / "saidas" / "plano-sincronizacao.md"
    plano.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Plano:", plano)

    video = project / "saidas" / "video-animado.mp4"
    if args.voice and not args.no_mux and video.exists():
        voice_duration = probe_duration(project / "animacao" / voice_rel)
        if voice_duration is None or total_s <= 0:
            raise SystemExit("BLOQUEADO: nao foi possivel validar a duracao da voz e do video.")
        diff = abs(voice_duration - total_s)
        if diff > 1.5:
            raise SystemExit(
                f"BLOQUEADO: voz ({voice_duration:.2f}s) difere do video ({total_s:.2f}s) "
                f"em {diff:.2f}s. Ajuste o texto ou a duracao das cenas antes de mixar."
            )
        sem = project / "saidas" / "video-sem-audio.mp4"
        out = project / "saidas" / "video-com-voz.mp4"
        print("Removendo áudio e mixando voz limpa...")
        run(["ffmpeg", "-y", "-i", str(video), "-an", "-c:v", "copy", str(sem)])
        run(["ffmpeg", "-y", "-i", str(sem), "-i", str(project / "animacao" / voice_rel),
             "-c:v", "copy", "-c:a", "aac", "-af", "apad", "-shortest", str(out)])
        print("Vídeo com voz:", out)
    elif args.voice and not video.exists():
        print("AVISO: saidas/video-animado.mp4 ainda nao existe; rode pipeline_s2.py --final --approved-preview.")


if __name__ == "__main__":
    main()
