"""Pipeline S2 (collage-motion | cartoon): roteiro.json -> storyboard + roteiro falado + still/sheet/animatic/preview.

Suporta 9:16 (Reels/TikTok/Shorts) e 16:9 (YouTube), qualquer nicho.
Para no PREVIEW para aprovacao do usuario; so roda --final com --approved-preview.
Renderiza via copia local do animacao/ para evitar timeout do Chromium em pastas sincronizadas.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def discover_skill():
    env = os.getenv("COLLAGE_SKILL_DIR")
    if env and (Path(env) / "scripts" / "collage.mjs").exists():
        return Path(env).resolve()
    home = Path.home()
    for cand in [
        ROOT / "vendor" / "collage-motion",
        home / ".claude" / "skills" / "collage-motion",
        home / ".local" / "share" / "opencode" / "skills" / "collage-motion",
        home / ".config" / "opencode" / "skills" / "collage-motion",
    ]:
        if (cand / "scripts" / "collage.mjs").exists():
            return cand.resolve()
    return None


DEFAULT_SKILL = discover_skill()
LOCAL_TMP = Path(tempfile.gettempdir()) / "opencode"

BACKGROUNDS = ["navy", "moss", "teal", "yellow", "purple", "red", "sky", "sand"]
POSES = ["point", "present", "point", "think", "present", "cheer"]
FACES = ["happy", "neutral", "happy", "thinking", "happy", "happy"]
ART_CYCLE = ["calendar", "banknote", "bar-chart", "phone", "magnifier", "arrow"]
DARK_BG = {"navy", "purple", "moss", "teal", "red"}
FORMATS = {
    "9:16": {"width": 1080, "height": 1920, "seconds_per_slide": 3.2},
    "16:9": {"width": 1920, "height": 1080, "seconds_per_slide": 5.0},
}
BG_HEX = {"navy": "#232A52", "moss": "#47705A", "teal": "#3F7F98", "yellow": "#ECBD46",
          "purple": "#5A4A84", "red": "#CF4530", "sky": "#9DC8E6", "sand": "#D6C6A0"}


def render_cmd(skill, cwd, style, *args):
    script = (Path(__file__).resolve().parent / "cartoon" / "cartoon.mjs") if style == "cartoon" else (skill / "scripts" / "collage.mjs")
    cmd = ["node", str(script), *args]
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (proc.stdout or "") + (proc.stderr or "")
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if proc.returncode != 0:
        raise RuntimeError(f"render {' '.join(args)} falhou (codigo {proc.returncode})")
    return out


def pick_art(title, text, idx):
    s = f"{title} {text}".lower()
    if re.search(r"calend|data|janeiro|fevereiro|2027|mes|dia|agenda", s):
        return "calendar"
    if re.search(r"salario|dinheiro|pagamento|beneficio|valor|reais|preco|custo", s):
        return "banknote"
    if re.search(r"acima|tabela|grafico|compar|faixa|numero", s):
        return "bar-chart"
    if re.search(r"cartao|final|digito|app|consulta|passo|site|extrato", s):
        return "phone" if idx % 2 == 0 else "magnifier"
    if re.search(r"link|veja|pagina|clique|acompanhe|inscreva", s):
        return "arrow"
    return ART_CYCLE[idx % len(ART_CYCLE)]


def fit_size(text, max_width, ceiling, floor, factor=0.90):
    return max(floor, min(ceiling, int(max_width / (max(1, len(text)) * factor))))


def font_chars():
    """Letras que a fonte do video sabe medir e desenhar."""
    metrics = ROOT / "vendor" / "collage-motion" / "kit" / "metrics.json"
    return set(json.loads(metrics.read_text(encoding="utf-8"))["adv"]) | {" "}


def clean_text(s, limit):
    """Caixa alta preservando acentos e simbolos (R$, %) que a fonte suporta."""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    if re.search("[ÃÂ][\u0080-\u00bf\u0152-\u2122]", s):
        try:
            s = s.encode("cp1252").decode("utf-8")
        except UnicodeError:
            pass
    s = unicodedata.normalize("NFC", s).upper()
    suportados = font_chars()
    s = "".join(c for c in s if c in suportados)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > limit:
        s = s[:limit].rsplit(" ", 1)[0].strip() or s[:limit]
    return s


def short_caption(t_title, t_text, limit=24):
    m = re.search(r"\d{1,2}/[A-Z]{3}\s*A\s*\d{1,2}/[A-Z]{3}", t_text)
    if m:
        return m.group(0)
    first = re.split(r"[.!?]", t_text)[0].strip()
    if len(first) <= limit:
        return first
    picked = []
    for w in first.split():
        if len(" ".join(picked + [w])) > limit:
            break
        picked.append(w)
    stop = {"A", "O", "DE", "DO", "DA", "DOS", "DAS", "E", "EM", "NO", "NA", "POR", "PELO", "PELA", "COM"}
    while picked and picked[-1].rstrip(",;:") in stop:
        picked.pop()
    return " ".join(picked) or t_title[:limit]


def split_narration(narracao, n_shots):
    text = re.sub(r"\s+", " ", str(narracao or "")).strip()
    if not text:
        return ["" for _ in range(n_shots)]
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()] or [text]
    while len(sentences) < n_shots:
        idx = max(range(len(sentences)), key=lambda i: len(sentences[i]))
        sub = [p.strip() for p in re.split(r",\s*", sentences[idx]) if p.strip()]
        if len(sub) < 2:
            break
        sentences = sentences[:idx] + sub + sentences[idx + 1:]
    falas = [[] for _ in range(n_shots)]
    for i, s in enumerate(sentences):
        falas[min(n_shots - 1, int(i * n_shots / len(sentences)))].append(s)
    return [" ".join(f) for f in falas]


def load_profile():
    p = Path(os.getenv("CONFIG_PERFIL", ROOT / "config" / "perfil.yaml"))
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        return {}
    try:
        import yaml
        return yaml.safe_load(p.read_text(encoding="utf-8-sig")) or {}
    except Exception:
        return {}


def layout(fmt):
    W, H = FORMATS[fmt]["width"], FORMATS[fmt]["height"]
    if fmt == "9:16":
        return dict(W=W, H=H, band_y=1480, band_h=500, art_x=(620, 100), art_y=480, art_scale=1.15,
                    host_x=(100, 440), host_y=780, host_scale=1.45,
                    title_cap=18, title_w=860, title_max=100, title_min=50,
                    cap_cap=24, cap_w=760, cap_max=60, cap_min=34,
                    ctm_style="vertical", floor_rel=0.78)
    return dict(W=W, H=H, band_y=840, band_h=240, art_x=(1250, 110), art_y=250, art_scale=1.15,
                host_x=(220, 1150), host_y=330, host_scale=1.05,
                title_cap=26, title_w=1400, title_max=96, title_min=48,
                cap_cap=40, cap_w=1300, cap_max=56, cap_min=32,
                ctm_style="horizontal", floor_rel=0.78)


def build_artifacts(project, slug, roteiro, force=False, style="collage", fmt="9:16", sps=None,
                    final=False):
    saidas = project / "saidas"
    anim = project / "animacao"
    slides = roteiro.get("slides") or []
    if not slides:
        raise SystemExit("roteiro.json sem 'slides'")
    if roteiro.get("titulo") == "TITULO DO VIDEO":
        raise SystemExit("BLOQUEADO: roteiro.json ainda e o exemplo de projetos/_modelo.")
    origem = hashlib.sha256(json.dumps([roteiro, style, fmt, sps], sort_keys=True).encode("utf-8")).hexdigest()
    L = layout(fmt)
    W, H = L["W"], L["H"]
    perfil = load_profile()
    title = roteiro.get("titulo", slug)
    narracao = roteiro.get("narracao", "")
    default_sps = sps or roteiro.get("seconds_per_slide") or FORMATS[fmt]["seconds_per_slide"]
    durations = [float(sl.get("duracao_s", default_sps)) for sl in slides]
    total_s = round(sum(durations), 2)
    n = len(slides)
    falas = split_narration(narracao, n)
    voice = roteiro.get("voz") or (perfil.get("marca", {}).get("voz") or "próxima, firme e direta")
    cta = roteiro.get("cta") or perfil.get("objetivo", {}).get("cta_padrao") or "Veja o completo na página. Link na bio."

    sb_path = saidas / "storyboard.json"
    scene_path = anim / "scenes" / slug / "scene.mjs"
    cartoon_path = anim / "cartoon" / f"{slug}.json"
    spoken_path = saidas / "roteiro-falado.md"
    still_path = anim / "stills" / f"{slug}-hook.json"
    style_file = cartoon_path if style == "cartoon" else scene_path

    anterior = json.loads(sb_path.read_text(encoding="utf-8-sig")) if sb_path.exists() else {}
    atual = style_file.exists() and anterior.get("meta", {}).get("origem") == origem
    if final and (force or not atual):
        raise SystemExit("BLOQUEADO: o roteiro ou o formato mudou desde a previa. "
                         "Gere e aprove uma nova previa antes do --final.")
    if atual and not force:
        print("Storyboard e cena existentes preservados (use --force-generate para recriar).")
        storyboard = anterior
    else:
        cenas, scene_shots, cartoon_shots, still_frames = [], [], [], []
        starts, acc = [], 0.0
        for i, sl in enumerate(slides):
            starts.append(round(acc, 2))
            acc += durations[i]
            bg = BACKGROUNDS[i % len(BACKGROUNDS)]
            art = pick_art(sl.get("titulo", ""), sl.get("texto", ""), i)
            pose = POSES[i % len(POSES)]
            face = FACES[i % len(FACES)]
            t_title = clean_text(sl.get("titulo", ""), L["title_cap"])
            t_caption = short_caption(t_title, clean_text(sl.get("texto", ""), 140), L["cap_cap"])
            cap_final = clean_text(cta, L["cap_cap"]) if i == n - 1 else t_caption
            title_size = fit_size(t_title, L["title_w"], L["title_max"], L["title_min"], 0.90)
            cap_size = fit_size(cap_final, L["cap_w"], L["cap_max"], L["cap_min"], 0.72)
            strip = "yellow" if i in (1, 2, n - 1) else ("cream" if bg in DARK_BG else "black")
            art_x = L["art_x"][i % 2]
            host_x = L["host_x"][i % 2]
            if fmt == "9:16":
                layers = [
                    {"type": "band", "y": L["band_y"], "height": L["band_h"], "color": "coffee"},
                    {"id": "art", "type": "art", "name": art, "x": art_x, "y": L["art_y"],
                     "scale": L["art_scale"], "at": 0.5 if i > 0 else 0.2, "enter": "pop" if i > 0 else "drop"},
                    {"id": "host", "type": "character", "name": "apresentadora", "face": face, "pose": pose,
                     "x": host_x, "y": L["host_y"], "scale": L["host_scale"]},
                    {"type": "text", "text": t_title, "place": "title", "size": title_size,
                     "ransom": "white,cream,yellow", "arrive": "drop"},
                    {"type": "text", "text": cap_final, "place": "caption", "size": cap_size,
                     "strip": strip, "tilt": -1.2 if i % 2 == 0 else 1.2, "at": 0.7},
                ]
            else:
                # 16:9: safe:false -> coordenadas explicitas (sem slots de app)
                layers = [
                    {"type": "band", "y": L["band_y"], "height": L["band_h"], "color": "coffee"},
                    {"id": "art", "type": "art", "name": art, "x": art_x, "y": L["art_y"],
                     "scale": L["art_scale"], "at": 0.5 if i > 0 else 0.2, "enter": "pop" if i > 0 else "drop"},
                    {"id": "host", "type": "character", "name": "apresentadora", "face": face, "pose": pose,
                     "x": host_x, "y": L["host_y"], "scale": L["host_scale"]},
                    {"type": "text", "text": t_title, "x": W / 2, "y": 150, "size": title_size,
                     "anchor": "middle", "ransom": "white,cream,yellow", "arrive": "drop"},
                    {"type": "text", "text": cap_final, "x": W / 2, "y": H - 80, "size": cap_size,
                     "anchor": "middle", "strip": strip, "tilt": -1.0 if i % 2 == 0 else 1.0, "at": 0.7},
                ]
            cartoon_shots.append({
                "duration": durations[i], "background": BG_HEX[bg],
                "floor": "#4B3327" if bg in ("navy", "purple") else "#7B5337",
                "prop": art, "propSide": "right" if i % 2 == 0 else "left",
                "pose": pose, "face": face, "title": t_title, "caption": cap_final,
                "strip": "#ECBD46" if i in (1, 2, n - 1) else "#1B1A20",
            })
            scene_shots.append({
                "duration": durations[i],
                **({"transition": "tear"} if i > 0 else {}),
                "background": {"color": bg, "seed": 1 + i * 2},
                "layers": layers,
                "actions": [{"at": 0, "target": "camera", "zoom": 1.08,
                             "on": "host", "duration": durations[i], "ease": "linear"}],
            })
            cenas.append({
                "id": f"cena_{i+1:02d}", "duracao_s": durations[i],
                "objetivo": "hook" if i == 0 else ("cta" if i == n - 1 else "dado"),
                "texto_tela": f"{t_title} / {cap_final}",
                "visual": f"{bg} + {art} + apresentadora({pose})",
                "motion": "tear + pop + slow push" if i > 0 else "drop + slow push",
                "fonte_visivel": "fontes em saidas/roteiro.json",
            })
            if i < 2:
                import copy
                still_layers = [copy.deepcopy(l) for l in layers if l.get("type") != "text" or l.get("at") is None]
                for l in still_layers:
                    l.pop("at", None)
                    l.pop("enter", None)
                    l.pop("arrive", None)
                    l.pop("id", None)
                still_frames.append({
                    "width": W, "height": H,
                    **({"safe": False} if fmt == "16:9" else {}),
                    "background": {"color": bg, "seed": 1 + i * 2},
                    "layers": still_layers,
                })

        storyboard = {
            "meta": {
                "projeto": slug, "origem": origem, "formato": fmt, "duracao_alvo_s": total_s,
                "nivel_animacao": "S2", "estilo": style,
                "stack": "cartoon (traço grosso)" if style == "cartoon" else "collage-motion (paper-cutout stop-motion)",
                "fps": 12, "resolucao": [W, H], "perfil": os.getenv("CONFIG_PERFIL", "config/perfil.yaml"),
                "scene": f"animacao/cartoon/{slug}.json" if style == "cartoon" else f"animacao/scenes/{slug}/scene.mjs",
                "cast": "animacao/characters.json",
            },
            "cenas": cenas,
            "roteiro_falado": {
                "arquivo": "saidas/roteiro-falado.md", "voz": voice,
                "cues": f"animacao/out/{slug}-cues.json",
                "cenas": [{"id": cenas[i]["id"], "inicio_s": starts[i],
                           "fim_s": round(starts[i] + durations[i], 2), "fala": falas[i]}
                          for i in range(n)],
            },
            "audio": {
                "voz": "a produzir: saidas/roteiro-falado.md -> animacao/audio/voice.mp3 (sem voz embutida no preview)",
                "efeitos": "collage: SFX de papel (remover com --silent); cartoon: sem SFX",
                "legendas": "burned-in",
            },
            "cta": {"texto": cta, "destino": "link na bio / UTM"},
            "alertas_factuais": roteiro.get("alertas_factuais", []),
        }
        sb_path.write_text(json.dumps(storyboard, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if style == "cartoon":
            cartoon_path.parent.mkdir(parents=True, exist_ok=True)
            cartoon_path.write_text(json.dumps({
                "name": slug, "style": "cartoon", "width": W, "height": H, "fps": 12,
                "sound": {"effects": 0, "builtin": False}, "shots": cartoon_shots,
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        else:
            scene_path.parent.mkdir(parents=True, exist_ok=True)
            root_opts = f"width: {W}, height: {H}, fps: 12, jitter: 1" + (", safe: false" if fmt == "16:9" else "")
            scene_path.write_text(
                "// Gerado por automacao/pipeline_s2.py a partir de saidas/roteiro.json.\n"
                "// Editar livremente; use --force-generate para regerar.\n"
                "export default {\n  " + root_opts + ",\n"
                "  shots: " + json.dumps(scene_shots, ensure_ascii=False, indent=2) + "\n};\n",
                encoding="utf-8",
            )
            still_path.parent.mkdir(parents=True, exist_ok=True)
            still_path.write_text(
                json.dumps({"name": f"{slug}-hook", "frames": still_frames}, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

    faded = storyboard.get("roteiro_falado", {}).get("cenas", [])
    total_sb = storyboard.get("meta", {}).get("duracao_alvo_s", total_s)
    table = "\n".join(f"| {c['id']} | {c['inicio_s']:.2f} – {c['fim_s']:.2f}s | {c['fala']} |" for c in faded)
    corrida = " ".join(c["fala"] for c in faded if c.get("fala"))
    words = len(corrida.split())
    wps = words / total_sb if total_sb else 0
    tpl = (ROOT / "templates" / "roteiro-falado.md").read_text(encoding="utf-8")
    rendered = (tpl.replace("{{TITULO}}", title).replace("{{SLUG}}", slug)
                   .replace("{{VOZ}}", voice).replace("{{DURACAO}}", f"{total_sb:.2f}")
                   .replace("{{N_CENAS}}", str(len(faded))).replace("{{N_PALAVRAS}}", str(words))
                   .replace("{{WPS}}", f"{wps:.1f}").replace("{{TABELA_CENAS}}", table)
                   .replace("{{VERSAO_CORRIDA}}", corrida))
    spoken_path.write_text(rendered, encoding="utf-8")

    chars = anim / "characters.json"
    if not chars.exists():
        chars.write_text(json.dumps({
            "apresentadora": {"body": "medium", "head": "round", "skin": "skin-medium",
                              "hair": {"style": "bun", "color": "coffee"},
                              "outfit": {"type": "shirt", "color": "teal", "detail": "yellow"},
                              "pants": "navy", "shoes": "black"}
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (anim / ".gitignore").write_text("out/\n.collage-cache/\n", encoding="utf-8")
    return storyboard, spoken_path


def run_renders(project, slug, skill, mode, style="collage", fmt="9:16"):
    anim = project / "animacao"
    local = LOCAL_TMP / f"video-{style}-{slug}-{int(dt.datetime.now().timestamp())}"
    shutil.copytree(anim, local, ignore=shutil.ignore_patterns("out", ".collage-cache", "*.mp4", "*.png", "*.jpg"))
    (local / "out").mkdir(exist_ok=True)
    scene_name = f"cartoon/{slug}.json" if style == "cartoon" else f"scenes/{slug}/scene.mjs"
    still_name = f"stills/{slug}-hook.json"

    print("[1/5] check ...")
    out_check = render_cmd(skill, local, style, "check", scene_name)
    if "warning(s)" in out_check and "no warnings" not in out_check:
        raise SystemExit(f"BLOQUEADO: check {style} com warnings. Corrija antes de renderizar.")
    print("[2/5] still ...")
    if style == "cartoon":
        render_cmd(skill, local, style, "frame", scene_name)
        print("[3/5] contact sheet ...")
        render_cmd(skill, local, style, "sheet", scene_name)
        print("[4/5] cues ...")
        render_cmd(skill, local, style, "cues", scene_name)
        print("[5/5] " + ("FINAL ..." if mode == "final" else "PREVIEW ..."))
        render_cmd(skill, local, style, mode, scene_name)
    else:
        render_cmd(skill, local, style, "frame", still_name)
        print("[3/5] contact sheet ...")
        render_cmd(skill, local, style, "film", slug, "--sheet", "--every", "0.5")
        print("[4/5] animatic + cues ...")
        render_cmd(skill, local, style, "film", slug, "--animatic")
        render_cmd(skill, local, style, "film", slug, "--cues")
        print("[5/5] " + ("FINAL ..." if mode == "final" else "PREVIEW ..."))
        render_cmd(skill, local, style, "film", slug, *(["--mp4", "--final"] if mode == "final" else ["--mp4"]))

    suffixes = ["-sheet.jpg", "-animatic.mp4", "-cues.json",
                "-preview.mp4" if mode != "final" else "-final.mp4"]
    if mode == "final":
        suffixes.append("-preview.mp4")
    (anim / "out").mkdir(exist_ok=True)
    for suffix in suffixes:
        src = local / "out" / f"{slug}{suffix}"
        if src.exists():
            shutil.copy2(src, anim / "out" / src.name)
    still_src = local / "out" / f"{slug}-hook.png"
    if still_src.exists():
        shutil.copy2(still_src, anim / "out" / still_src.name)
    if mode == "final":
        final = anim / "out" / f"{slug}-final.mp4"
        if final.exists():
            shutil.copy2(final, project / "saidas" / "video-animado.mp4")


def main():
    ap = argparse.ArgumentParser(description="Pipeline S2 (collage/cartoon) — 9:16 e 16:9")
    ap.add_argument("--project", required=True)
    ap.add_argument("--style", choices=["collage", "cartoon"], default=os.getenv("VIDEO_STYLE", "collage"))
    ap.add_argument("--format", choices=["9:16", "16:9"], default=os.getenv("VIDEO_FORMAT", "9:16"))
    ap.add_argument("--seconds-per-slide", type=float, default=None)
    ap.add_argument("--skill-dir", default=str(DEFAULT_SKILL or ""))
    ap.add_argument("--mode", choices=["preview", "final"], default="preview")
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--approved-preview", action="store_true")
    ap.add_argument("--force-generate", action="store_true")
    ap.add_argument("--skip-render", action="store_true")
    args = ap.parse_args()

    raw = Path(args.project)
    candidates = [raw.resolve(), (ROOT / "automacao" / raw).resolve(), (ROOT / raw).resolve(),
                  (ROOT / "examples" / raw.name).resolve(), (ROOT / raw.name).resolve()]
    project = next((c for c in candidates if (c / "saidas" / "roteiro.json").exists() or (c / "roteiro.json").exists()), candidates[0])
    slug = project.name
    roteiro_path = project / "saidas" / "roteiro.json"
    if not roteiro_path.exists():
        roteiro_path = project / "roteiro.json"
    if not roteiro_path.exists():
        raise SystemExit(f"roteiro.json nao encontrado em {project} (saidas/roteiro.json ou roteiro.json)")
    (project / "saidas").mkdir(exist_ok=True)
    roteiro = json.loads(roteiro_path.read_text(encoding="utf-8-sig"))
    fmt = args.format if args.format != "9:16" else (roteiro.get("formato") or args.format)
    mode = "final" if args.final else args.mode
    if mode == "final" and not args.approved_preview:
        raise SystemExit("BLOQUEADO: --final exige --approved-preview (aprove roteiro falado + preview antes).")
    skill = Path(args.skill_dir) if args.skill_dir else None
    if args.style == "collage" and (not skill or not (skill / "scripts" / "collage.mjs").exists()):
        raise SystemExit("Skill collage-motion nao encontrada. Defina COLLAGE_SKILL_DIR ou use --style cartoon (nao depende dela).")

    storyboard, spoken = build_artifacts(project, slug, roteiro, force=args.force_generate,
                                         style=args.style, fmt=fmt, sps=args.seconds_per_slide,
                                         final=mode == "final")
    print(f"Estilo: {args.style} | Formato: {fmt} | Storyboard: {project / 'saidas' / 'storyboard.json'}")
    print("Roteiro falado:", spoken)
    if args.skip_render:
        return
    run_renders(project, slug, skill, mode, style=args.style, fmt=fmt)
    if mode == "preview":
        print("\n=== AGUARDANDO APROVACAO DE TESTE ===")
        print("1) Roteiro falado:", spoken)
        print("2) Preview:", project / "animacao" / "out" / f"{slug}-preview.mp4")
        print("3) Contact sheet:", project / "animacao" / "out" / f"{slug}-sheet.jpg")
        print("Para final: python automacao/pipeline_s2.py --project <pauta> --final --approved-preview")
    else:
        print("\nFINAL:", project / "saidas" / "video-animado.mp4")
        print("Proximo: python automacao/audio_sync.py --project <pauta> --voice animacao/audio/voice.mp3")


if __name__ == "__main__":
    main()
