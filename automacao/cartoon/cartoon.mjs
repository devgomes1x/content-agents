// Renderizador local de vídeo CARTOON (traço grosso, cores chapadas, expressivo).
// Usa o mesmo storyboard simplificado gerado por pipeline_s2.py --style cartoon.
// Dependencias: playwright-core (reutiliza o do skill collage-motion) + ffmpeg.
// Sem API paga, sem voz embutida (narração externa via sound.narration).
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { spawnSync } from "node:child_process";

const require = createRequire(import.meta.url);
const home = process.env.USERPROFILE || process.env.HOME || "";
const repoRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1")), "..", "..");
const nodeCandidates = [
  path.join(repoRoot, "node_modules", "playwright-core"),
  path.join(repoRoot, "vendor", "collage-motion", "node_modules", "playwright-core"),
  process.env.COLLAGE_SKILL_DIR ? path.join(process.env.COLLAGE_SKILL_DIR, "node_modules", "playwright-core") : "",
  path.join(home, ".claude", "skills", "collage-motion", "node_modules", "playwright-core"),
].filter(Boolean);
let chromium;
for (const mod of nodeCandidates) {
  try { ({ chromium } = require(mod)); break; } catch {}
}
if (!chromium) ({ chromium } = require("playwright-core"));

const DRAW_FPS = 12, VIDEO_FPS = 24;
const INK = "#1B1A20";
const FONT = "'Arial Black', Impact, 'Segoe UI Black', sans-serif";

function esc(s) {
  return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function propSvg(name, x, y, scale, pop) {
  const tr = `translate(${x},${y}) scale(${(scale * pop).toFixed(3)})`;
  const body = {
    calendar: `<rect x="0" y="40" width="300" height="300" rx="18" fill="#F4EFE3" stroke="${INK}" stroke-width="10"/>
      <rect x="0" y="40" width="300" height="80" rx="18" fill="#CF4530" stroke="${INK}" stroke-width="10"/>
      <rect x="52" y="10" width="22" height="60" rx="8" fill="#44464F" stroke="${INK}" stroke-width="6"/>
      <rect x="226" y="10" width="22" height="60" rx="8" fill="#44464F" stroke="${INK}" stroke-width="6"/>
      ${[0, 1, 2].map(r => [0, 1, 2, 3].map(c =>
        `<rect x="${34 + c * 64}" y="${148 + r * 58}" width="44" height="38" rx="6" fill="${r === 1 && c === 2 ? "#ECBD46" : "#D6C6A0"}" stroke="${INK}" stroke-width="5"/>`).join("")).join("")}`,
    banknote: `<rect x="0" y="0" width="300" height="180" rx="16" fill="#5F9C6C" stroke="${INK}" stroke-width="10"/>
      <rect x="18" y="18" width="264" height="144" rx="10" fill="none" stroke="#2F5E3D" stroke-width="6" stroke-dasharray="12 8"/>
      <circle cx="150" cy="90" r="52" fill="#ECBD46" stroke="${INK}" stroke-width="8"/>
      <text x="150" y="112" text-anchor="middle" font-family="${FONT}" font-size="62" fill="${INK}">$</text>`,
    "bar-chart": `<rect x="10" y="20" width="52" height="180" rx="8" fill="#ECBD46" stroke="${INK}" stroke-width="8"/>
      <rect x="78" y="70" width="52" height="130" rx="8" fill="#3F7F98" stroke="${INK}" stroke-width="8"/>
      <rect x="146" y="110" width="52" height="90" rx="8" fill="#CF4530" stroke="${INK}" stroke-width="8"/>
      <rect x="214" y="45" width="52" height="155" rx="8" fill="#5F9C6C" stroke="${INK}" stroke-width="8"/>
      <line x1="0" y1="210" x2="280" y2="210" stroke="${INK}" stroke-width="10" stroke-linecap="round"/>`,
    phone: `<rect x="0" y="0" width="220" height="390" rx="28" fill="#232A52" stroke="${INK}" stroke-width="10"/>
      <rect x="16" y="34" width="188" height="310" rx="12" fill="#F4EFE3" stroke="${INK}" stroke-width="7"/>
      ${[0, 1, 2, 3].map(i => `<rect x="${38 + (i % 2) * 84}" y="${62 + Math.floor(i / 2) * 88}" width="70" height="70" rx="12" fill="${["#E7842D", "#ECBD46", "#5F9C6C", "#E499A5"][i]}" stroke="${INK}" stroke-width="6"/>`).join("")}
      <circle cx="110" cy="370" r="12" fill="#8F9096" stroke="${INK}" stroke-width="5"/>`,
    magnifier: `<circle cx="110" cy="110" r="86" fill="#9DC8E6" stroke="${INK}" stroke-width="12"/>
      <path d="M60 80 Q90 50 130 60" fill="none" stroke="#FFFFFF" stroke-width="12" stroke-linecap="round"/>
      <line x1="172" y1="172" x2="250" y2="250" stroke="${INK}" stroke-width="26" stroke-linecap="round"/>
      <line x1="172" y1="172" x2="250" y2="250" stroke="#B88A5C" stroke-width="14" stroke-linecap="round"/>`,
    arrow: `<path d="M10 90 L160 90 L160 20 L280 110 L160 200 L160 130 L10 130 Z" fill="#ECBD46" stroke="${INK}" stroke-width="10" stroke-linejoin="round"/>`,
    check: `<path d="M30 110 L90 170 L195 45" fill="none" stroke="#5F9C6C" stroke-width="34" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M30 110 L90 170 L195 45" fill="none" stroke="${INK}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>`,
  };
  return `<g transform="${tr}">${body[name] || body.calendar}</g>`;
}

function characterSvg(pose, face, blink, bob, x, y, scale) {
  const arm = {
    point: { right: -95, left: 10 },
    present: { right: -58, left: 8 },
    think: { right: -12, left: 5 },
    cheer: { right: -145, left: 145 },
    idle: { right: 4, left: -4 },
  }[pose] || { right: -95, left: 10 };
  const eyes = blink
    ? `<path d="M162 196 Q182 186 202 196" fill="none" stroke="${INK}" stroke-width="8" stroke-linecap="round"/>
       <path d="M248 196 Q268 186 288 196" fill="none" stroke="${INK}" stroke-width="8" stroke-linecap="round"/>`
    : `<ellipse cx="182" cy="196" rx="19" ry="23" fill="#FFFFFF" stroke="${INK}" stroke-width="6"/>
       <ellipse cx="268" cy="196" rx="19" ry="23" fill="#FFFFFF" stroke="${INK}" stroke-width="6"/>
       <circle cx="186" cy="200" r="9" fill="${INK}"/><circle cx="272" cy="200" r="9" fill="${INK}"/>`;
  const brows = face === "thinking"
    ? `<path d="M158 162 L206 152 M244 166 L292 174" stroke="${INK}" stroke-width="9" stroke-linecap="round"/>`
    : `<path d="M158 164 L206 158 M244 158 L292 164" stroke="${INK}" stroke-width="9" stroke-linecap="round"/>`;
  const mouth = ({
    happy: `<path d="M192 246 Q225 282 258 246 Z" fill="#CF4530" stroke="${INK}" stroke-width="7"/>`,
    surprised: `<ellipse cx="225" cy="258" rx="18" ry="24" fill="#CF4530" stroke="${INK}" stroke-width="7"/>`,
    thinking: `<path d="M196 258 Q225 244 254 258" fill="none" stroke="${INK}" stroke-width="8" stroke-linecap="round"/>`,
    neutral: `<path d="M200 258 L250 258" stroke="${INK}" stroke-width="8" stroke-linecap="round"/>`,
  })[face] || `<path d="M192 246 Q225 282 258 246 Z" fill="#CF4530" stroke="${INK}" stroke-width="7"/>`;

  return `<g transform="translate(${x},${y + bob}) scale(${scale})">
    <!-- pernas -->
    <rect x="150" y="510" width="52" height="130" rx="14" fill="#232A52" stroke="${INK}" stroke-width="9"/>
    <rect x="248" y="510" width="52" height="130" rx="14" fill="#232A52" stroke="${INK}" stroke-width="9"/>
    <ellipse cx="176" cy="648" rx="44" ry="20" fill="${INK}"/>
    <ellipse cx="274" cy="648" rx="44" ry="20" fill="${INK}"/>
    <!-- bracos -->
    <g transform="rotate(${arm.left}, 130, 350)"><rect x="96" y="340" width="46" height="155" rx="22" fill="#3F7F98" stroke="${INK}" stroke-width="9"/>
      <circle cx="119" cy="505" r="24" fill="#C48E64" stroke="${INK}" stroke-width="7"/></g>
    <g transform="rotate(${arm.right}, 320, 350)"><rect x="298" y="340" width="46" height="155" rx="22" fill="#3F7F98" stroke="${INK}" stroke-width="9"/>
      <circle cx="321" cy="505" r="24" fill="#C48E64" stroke="${INK}" stroke-width="7"/></g>
    <!-- torso -->
    <rect x="116" y="320" width="218" height="220" rx="34" fill="#3F7F98" stroke="${INK}" stroke-width="10"/>
    <path d="M205 320 L245 320 L238 370 L225 390 L212 370 Z" fill="#ECBD46" stroke="${INK}" stroke-width="7"/>
    <!-- cabeca -->
    <circle cx="225" cy="200" r="112" fill="#C48E64" stroke="${INK}" stroke-width="10"/>
    <path d="M116 186 Q120 86 225 86 Q330 86 334 186 Q300 140 225 148 Q150 140 116 186 Z" fill="#4B3327" stroke="${INK}" stroke-width="9"/>
    <circle cx="225" cy="66" r="52" fill="#4B3327" stroke="${INK}" stroke-width="9"/>
    ${brows}${eyes}${mouth}
  </g>`;
}

function titleSvg(text, size, W, topY) {
  const letters = [...String(text)];
  const papers = ["#F4EFE3", "#ECBD46", "#E9DFC6", "#F4EFE3", "#C79838"];
  let x = (W - letters.length * (size * 0.72)) / 2;
  const pieces = letters.map((ch, i) => {
    const w = Math.max(38, size * (ch === " " ? 0.45 : 0.72));
    const y = topY + ((i * 7) % 13) - 6;
    const rot = ((i * 5) % 9) - 4;
    const g = `<g transform="rotate(${rot}, ${x + w / 2}, ${y + size / 2})">
      ${ch === " " ? "" : `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}" height="${(size * 1.18).toFixed(1)}" rx="4" fill="${papers[i % papers.length]}" stroke="${INK}" stroke-width="5"/>
      <text x="${(x + w / 2).toFixed(1)}" y="${(y + size * 0.92).toFixed(1)}" text-anchor="middle" font-family="${FONT}" font-size="${size}" fill="${INK}">${esc(ch)}</text>`}
    </g>`;
    x += w;
    return g;
  });
  return `<g>${pieces.join("")}</g>`;
}

function captionSvg(text, size, strip, W, y) {
  const w = Math.min(W * 0.78, Math.max(320, text.length * size * 0.66 + 70));
  const x = (W - w) / 2 - 34;
  return `<g transform="rotate(-1.2, ${W / 2}, ${y + 40})">
    <rect x="${x.toFixed(1)}" y="${y}" width="${w.toFixed(1)}" height="${size + 44}" rx="14" fill="${strip}" stroke="${INK}" stroke-width="8"/>
    <text x="${(x + w / 2).toFixed(1)}" y="${y + size + 14}" text-anchor="middle" font-family="${FONT}" font-size="${size}" fill="${strip === "#ECBD46" ? INK : "#F4EFE3"}">${esc(text)}</text>
  </g>`;
}

function shotSvg(shot, t, W, H) {
  const dur = shot.duration || 3.2;
  const pop = t < 0.25 ? 0.4 + (t / 0.25) * 0.75 : t < 0.42 ? 1.15 - ((t - 0.25) / 0.17) * 0.15 : 1;
  const bob = Math.sin(t * 4.2) * 5;
  const blink = (Math.floor(t * 12) % 37) === 20;
  const zoom = 1 + (0.08 * Math.min(1, t / dur));
  const strip = shot.strip || "#1B1A20";
  const landscape = W > H;
  const s = H / 1920;
  const titleSize = Math.min(landscape ? 96 : 96, Math.max(50, Math.floor((W * 0.8) / (Math.max(1, (shot.title || "").length) * 0.78))));
  const capSize = Math.min(58, Math.max(34, Math.floor((W * 0.7) / (Math.max(1, (shot.caption || "").length) * 0.68))));
  const propX = (shot.propSide === "left") ? W * 0.06 : W * 0.66;
  const charX = (shot.propSide === "left") ? W * 0.44 : W * 0.12;
  const topY = landscape ? H * 0.08 : 252;
  const capY = landscape ? H - 150 : 1320;
  const floorY = Math.round(H * 0.78);
  const brand = shot.brand || "FONTE OFICIAL";
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
    <rect width="${W}" height="${H}" fill="${shot.background || "#3E6FD0"}"/>
    <g opacity="0.12" fill="#FFFFFF">
      ${[0, 1, 2, 3, 4, 5].map(i => `<circle cx="${120 + (i * 190) % (W - 120)}" cy="${180 + (i * 310) % (H - 300)}" r="${18 + (i % 3) * 10}"/>`).join("")}
    </g>
    <rect x="0" y="${floorY}" width="${W}" height="${H - floorY}" fill="${shot.floor || "#7B5337"}" stroke="${INK}" stroke-width="10"/>
    <g transform="translate(${W / 2},${H / 2}) scale(${zoom.toFixed(3)}) translate(${-W / 2},${-H / 2})">
      ${propSvg(shot.prop || "calendar", propX, landscape ? H * 0.26 : 500, (shot.propScale || 1.1) * (landscape ? 1.15 : 1), pop)}
      ${characterSvg(shot.pose || "point", shot.face || "happy", blink, bob, charX, landscape ? H * 0.30 : 780, 1.45 * (landscape ? s * 1.25 : 1))}
    </g>
    ${titleSvg(shot.title || "", titleSize, W, topY)}
    ${t >= 0.6 ? captionSvg(shot.caption || "", capSize, strip, W, capY) : ""}
    <text x="${W / 2}" y="${H - 36}" text-anchor="middle" font-family="Arial, sans-serif" font-size="${landscape ? 26 : 30}" font-weight="bold" fill="#F4EFE3" opacity="0.85">${esc(brand)}</text>
  </svg>`;
}

function html(svg, W, H) {
  return `<!doctype html><html><head><meta charset="utf-8"><style>
    html,body{margin:0;padding:0;width:${W}px;height:${H}px;overflow:hidden;background:#000}
    svg{display:block;width:${W}px;height:${H}px}
  </style></head><body>${svg}</body></html>`;
}

function ffmpeg(args) {
  const r = spawnSync("ffmpeg", args, { encoding: "utf8" });
  if (r.status !== 0) throw new Error("ffmpeg falhou: " + (r.stderr || "").slice(-1500));
}

function loadStory(p) {
  return JSON.parse(fs.readFileSync(p, "utf8"));
}

function checkStory(sb, shots) {
  const warns = [];
  if (!Array.isArray(shots) || !shots.length) warns.push("sem shots");
  shots.forEach((s, i) => {
    if (!s.title) warns.push(`shot ${i + 1}: sem title`);
    if ((s.caption || "").length > 40) warns.push(`shot ${i + 1}: caption longa (${s.caption.length})`);
    if (!s.duration || s.duration < 1) warns.push(`shot ${i + 1}: duration invalida`);
  });
  return warns;
}

async function main() {
  const [cmd, file, ...opts] = process.argv.slice(2);
  if (!cmd || !file) {
    console.log("uso: cartoon.mjs <check|frame|sheet|animatic|preview|final|cues> <storyboard.json> [--silent]");
    return;
  }
  const sbPath = path.resolve(file);
  const sb = loadStory(sbPath);
  const shots = sb.shots || [];
  const warns = checkStory(sb, shots);
  if (warns.length) {
    console.log(warns.map(w => "warning: " + w).join("\n"));
    if (cmd === "check") return;
    throw new Error("storyboard com warnings; corrija antes de renderizar");
  }
  const W = sb.width || 1080, H = sb.height || 1920;
  const name = sb.name || path.basename(sbPath, ".json");
  const outDir = path.resolve("out");
  fs.mkdirSync(outDir, { recursive: true });
  const total = shots.reduce((a, s) => a + s.duration, 0);
  if (cmd === "check") {
    console.log(`checked: ${shots.length} shot(s), ${total.toFixed(2)} s, estilo cartoon · no warnings`);
    return;
  }

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  const framesDir = path.join(outDir, `.cartoon-${name}-frames`);
  fs.mkdirSync(framesDir, { recursive: true });
  let acc = 0;
  const drawings = [];
  for (let si = 0; si < shots.length; si++) {
    const s = shots[si];
    const n = Math.max(1, Math.round(s.duration * DRAW_FPS));
    for (let d = 0; d < n; d++) {
      const t = d / DRAW_FPS;
      await page.setContent(html(shotSvg(s, t, W, H), W, H));
      const fp = path.join(framesDir, `f_${String(drawings.length).padStart(4, "0")}.jpg`);
      await page.screenshot({ path: fp, type: "jpeg", quality: 90 });
      drawings.push({ fp, t: acc + t, si, shot: s });
    }
    acc += n / DRAW_FPS;
  }
  await browser.close();

  const pick = (every) => drawings.filter((_, i) => i % Math.round(every * DRAW_FPS) === 0);
  if (cmd === "frame" || cmd === "sheet") {
    const sel = cmd === "frame" ? [drawings[0], drawings[Math.min(drawings.length - 1, Math.round(3.2 * DRAW_FPS))]] : pick(0.5);
    const targets = sel.map(d => d.fp);
    const cols = cmd === "frame" ? 2 : 5;
    const rows = Math.ceil(targets.length / cols);
    const scale = cmd === "frame" ? 0.5 : 0.25;
    const out = path.join(outDir, cmd === "frame" ? `${name}-hook.png` : `${name}-sheet.jpg`);
    // monta grade via ffmpeg tile=WxH
    const listFile = path.join(framesDir, "tile.txt");
    fs.writeFileSync(listFile, targets.map(f => `file '${f}'`).join("\n"), "utf8");
    ffmpeg(["-y", "-f", "concat", "-safe", "0", "-i", listFile,
      "-vf", `scale=${Math.round(W * scale)}:${Math.round(H * scale)},tile=${cols}x${rows}`,
      "-frames:v", "1", out]);
    console.log(`${cmd}: ${path.relative(process.cwd(), out)} (${targets.length} quadros)`);
    return;
  }
  if (cmd === "cues") {
    const cues = drawings.filter((_, i) => i % Math.round(0.5 * DRAW_FPS) === 0).map(d => ({ t: +d.t.toFixed(2), shot: d.si + 1, kind: "shot" }));
    const out = path.join(outDir, `${name}-cues.json`);
    fs.writeFileSync(out, JSON.stringify({ style: "cartoon", fps: DRAW_FPS, duration: +total.toFixed(2), cues }, null, 2), "utf8");
    console.log("cues:", path.relative(process.cwd(), out), cues.length);
    return;
  }
  if (cmd === "animatic" || cmd === "preview" || cmd === "final") {
    const sel = cmd === "animatic" ? pick(0.5) : drawings;
    const listFile = path.join(framesDir, "video.txt");
    const step = 1 / DRAW_FPS;
    fs.writeFileSync(listFile, sel.map(d => `file '${d.fp}'\nduration ${step.toFixed(6)}`).join("\n") + `\nfile '${sel[sel.length - 1].fp}'\n`, "utf8");
    const outName = cmd === "animatic" ? `${name}-animatic.mp4` : cmd === "final" ? `${name}-final.mp4` : `${name}-preview.mp4`;
    const out = path.join(outDir, outName);
    const scaleArg = cmd === "animatic" ? `${Math.round(W / 4)}:${Math.round(H / 4)}`
      : cmd === "final" ? `${W}:${H}` : `${Math.round(W / 2)}:${Math.round(H / 2)}`;
    const args = ["-y", "-f", "concat", "-safe", "0", "-i", listFile,
      "-vf", `scale=${scaleArg},format=yuv420p`, "-r", String(cmd === "animatic" ? 2 : VIDEO_FPS)];
    const voice = sb.sound?.narration && !opts.includes("--silent") ? path.resolve(sb.sound.narration) : null;
    if (voice && fs.existsSync(voice)) {
      args.push("-i", voice, "-shortest", "-c:a", "aac");
    } else {
      args.push("-an");
    }
    args.push(out);
    ffmpeg(args);
    console.log(`video: ${path.relative(process.cwd(), out)} (${sel.length} desenhos, ${scaleArg})`);
    return;
  }
}

main().catch(e => { console.error(e.message); process.exit(1); });
