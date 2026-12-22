import json, os, shutil, subprocess, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def load_font(size):
    for name in ["arial.ttf", "Arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    return ImageFont.load_default()


def wrap(text, width=22):
    lines = []
    for para in str(text).split("\n"):
        lines.extend(textwrap.wrap(para, width=width) or [""])
    return lines[:8]


def make_slide(slide, idx, total, out_path, cfg):
    v = cfg["video"]
    W, H = v["width"], v["height"]
    img = Image.new("RGB", (W, H), v["bg_color"])
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 180], fill=v["accent_color"])
    font_brand = load_font(54)
    font_title = load_font(v["font_size_title"])
    font_body = load_font(v["font_size_body"])
    font_footer = load_font(36)
    brand = cfg["project"]["name"].upper()
    d.text((60, 60), brand, fill="#111111", font=font_brand)
    y = 260
    title = slide.get("titulo", "")
    for line in wrap(title, 18):
        d.text((60, y), line, fill=v["accent_color"], font=font_title)
        y += 90
    y += 30
    for line in wrap(slide.get("texto", ""), 24):
        d.text((60, y), line, fill=v["text_color"], font=font_body)
        y += 68
    footer = f"{idx+1}/{total}  |  informacao com fonte oficial"
    d.text((60, H-120), footer, fill="#CCCCCC", font=font_footer)
    img.save(out_path)


def tts_openai(text, out_mp3):
    # opcional: requer OPENAI_API_KEY. No modo sem API, rode com --no-audio.
    from openai import OpenAI
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    model = os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts")
    voice = os.getenv("OPENAI_TTS_VOICE", "alloy")
    speech = client.audio.speech.create(model=model, voice=voice, input=text)
    out_mp3 = Path(out_mp3)
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    out_mp3.write_bytes(speech.read())


def _find_ffmpeg():
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg
    # fallback: imageio-ffmpeg (pip install imageio-ffmpeg)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def render_video(roteiro_json, out_mp4, cfg, make_audio=True):
    roteiro = json.loads(Path(roteiro_json).read_text(encoding="utf-8-sig"))
    out_mp4 = Path(out_mp4)
    work = out_mp4.parent / "tmp_render"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)
    slides = roteiro.get("slides", [])
    if not slides:
        raise SystemExit("roteiro sem slides")
    for i, s in enumerate(slides):
        make_slide(s, i, len(slides), work / f"slide_{i:02d}.png", cfg)
    ffmpeg = _find_ffmpeg()
    if not ffmpeg:
        print("AVISO: ffmpeg nao encontrado. Slides gerados em:", work)
        print("Instale: winget install Gyan.FFmpeg  (ou: pip install imageio-ffmpeg)")
        return None
    sec = cfg["video"].get("seconds_per_slide", 5)
    concat = work / "slides.txt"
    lines = []
    for i in range(len(slides)):
        lines.append(f"file 'slide_{i:02d}.png'")
        lines.append(f"duration {sec}")
    lines.append(f"file 'slide_{len(slides)-1:02d}.png'")
    concat.write_text("\n".join(lines), encoding="utf-8")
    video_only = work / "video.mp4"
    cmd = [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
           "-vf", f"scale={cfg['video']['width']}:{cfg['video']['height']},format=yuv420p",
           "-r", str(cfg["video"]["fps"]), str(video_only)]
    subprocess.run(cmd, check=True)
    audio_path = work / "voz.mp3"
    audio_ok = False
    if make_audio:
        try:
            tts_openai(roteiro.get("narracao") or roteiro.get("legenda") or roteiro["titulo"], audio_path)
            audio_ok = audio_path.exists() and audio_path.stat().st_size > 0
        except Exception as e:
            print("AVISO: TTS falhou (seguindo sem audio):", e)
    if audio_ok:
        cmd = [ffmpeg, "-y", "-i", str(video_only), "-i", str(audio_path),
               "-shortest", "-c:v", "copy", "-c:a", "aac", str(out_mp4)]
    else:
        cmd = [ffmpeg, "-y", "-i", str(video_only), "-c:v", "copy", str(out_mp4)]
    subprocess.run(cmd, check=True)
    print("Video gerado:", out_mp4)
    return str(out_mp4)
