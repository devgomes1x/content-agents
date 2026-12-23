# Automação — Agência de Vídeo IA

Todos os comandos abaixo são rodados da **raiz do repositório**. Sem segredos no código: copie `.env.example` para `.env`.

## L1 — Vídeo animado S2 (collage ou cartoon; 9:16 ou 16:9)
Requer Python 3.10+, Node 18+, `ffmpeg` e `npm install` na raiz (instala `playwright-core`, usado por **ambos** os estilos). A skill `collage-motion` já está incluída em `vendor/collage-motion/` — sem dependência externa; `COLLAGE_SKILL_DIR` é opcional para apontar para outra cópia.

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

**Rodar no Claude (sem `ANTHROPIC_API_KEY`, usando a conta logada no Claude Code):**
```powershell
python automacao/gerar_agentes_claude.py   # 15 custom agents em .claude/agents.json
python automacao/orquestrador.py --project ../projetos/001-meu-tema --pipeline FULL --backend claude-cli --web-search
powershell -ExecutionPolicy Bypass -File automacao/rodar-claude.ps1 -Projeto ../projetos/001-meu-tema -WebSearch
powershell -ExecutionPolicy Bypass -File automacao/instalar_skill_claude.ps1   # instala skill + /agencia
```
No backend `claude-cli`, cada mini agente é ativado como custom agent (`claude -p --agents .claude/agents.json --agent <nome>`), com gerador `sonnet` (`CLAUDE_MODEL`) e Revisor `opus` (`CLAUDE_REVIEW_MODEL`).

Ver `playbooks/operacao-l3.md` e `automacao/CONTRATO-API.md`.
