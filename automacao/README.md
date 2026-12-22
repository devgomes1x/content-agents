# Automação — Agência de Vídeo IA

Todos os comandos abaixo são rodados da **raiz do repositório**. Sem segredos no código: copie `.env.example` para `.env`.

## L1 — Vídeo animado S2 (collage ou cartoon; 9:16 ou 16:9)
Requer Python 3.10+, Node 18+ e `ffmpeg`. Para `--style collage`, instale a skill `collage-motion` e aponte `COLLAGE_SKILL_DIR` (ou `~/.claude/skills/collage-motion`). `--style cartoon` não depende dela.

```powershell
python automacao/nova_pauta.py --slug "001-meu-tema" --titulo "Meu tema"
# preencher projetos/001-meu-tema/pesquisa.md e saidas/roteiro.json
python automacao/pipeline_s2.py --project ../projetos/001-meu-tema --style collage --format 9:16
python automacao/pipeline_s2.py --project ../projetos/001-meu-tema --final --approved-preview
python automacao/audio_sync.py --project ../projetos/001-meu-tema --voice animacao/audio/voice.mp3
```

Gera até o **preview** e para: `saidas/storyboard.json`, `saidas/roteiro-falado.md`, `animacao/out/<slug>-{hook.png,sheet.jpg,animatic.mp4,cues.json,preview.mp4}`.

- `--format 16:9` → 1920×1080 (YouTube), com `safe: false` e layout horizontal.
- `--seconds-per-slide 5` ou `duracao_s` por slide no `roteiro.json` → vídeos longos.
- `--style collage`: paper-cutout via `collage-motion`; `--style cartoon`: traço grosso via `automacao/cartoon/cartoon.mjs` (sem SFX).

Render via cópia em `%TEMP%/opencode` (evita timeout do Chromium em pastas sincronizadas).

## L1 legado — S0 (slides estáticos)
```powershell
python automacao/pipeline.py --project ../projetos/001-meu-tema --render-video --no-audio
python automacao/pipeline.py --project ../projetos/001-meu-tema --publicar youtube
```

## L2 / L3 — Orquestração, voz, publicação e métricas
```powershell
python automacao/orquestrador.py --project ../projetos/001-meu-tema --pipeline D --dry-run
python automacao/orquestrador.py --project ../projetos/001-meu-tema --pipeline FULL --dry-run
python automacao/orquestrador.py --project ../projetos/001-meu-tema --pipeline A --web-search
python automacao/gerar_voz.py --project ../projetos/001-meu-tema --dry-run
python automacao/publicar_api.py --project ../projetos/001-meu-tema --manual
python automacao/metricas.py
```

`orquestrador.py` executa os 15 agentes com o contrato de cada um, **busca web real no Espião** (`--web-search`: Tavily → OpenAI web_search → DuckDuckGo gratuito), **exige Revisor em provedor diferente do gerador** (ou `--allow-same-model`, registrado como aviso no `execucao.jsonl`) e faz **loop de correção** `REPROVADO → agente responsável → Revisor` (`--max-retries 2`). Um `responsavel: <agente>` em `aprovacao.md` dirige o reenvio.

Ver `playbooks/operacao-l3.md` e `automacao/CONTRATO-API.md`.
