# Agência de Vídeo IA — mini agentes + automação de vídeo animado

![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Node 18+](https://img.shields.io/badge/node-18%2B-brightgreen)
![Formatos](https://img.shields.io/badge/formatos-9%3A16%20%7C%2016%3A9-purple)
![Estilos](https://img.shields.io/badge/estilos-collage%20%7C%20cartoon-orange)

Sistema aberto para produzir vídeos com **15 mini agentes**, roteamento de modelos (Claude / ChatGPT / Codex) e renderização local de **vídeo animado sem API paga de imagem**. Funciona para **qualquer nicho** (educação, finanças, tecnologia, saúde, negócios...) e dois formatos:

- **9:16** — Reels / TikTok / YouTube Shorts (15–45s)
- **16:9** — YouTube longo (45–180s+)

## O que dá para fazer
1. **Pesquisa verificável** (Espião) com dossiê e fontes.
2. **Estratégia** (Oráculo) com ângulo, promessa verdadeira e CTA.
3. **Roteiro + roteiro falado** (`roteiro.json` + `roteiro-falado.md`) com a fala exata por cena, pronta para gravação ou TTS.
4. **Vídeo animado em 2 estilos**, escolhidos antes de produzir:
   - `collage`: paper-cutout stop-motion via skill **`vendor/collage-motion/`** (incluída no repositório; papel recortado, rasgo entre cenas, SFX de papel).
   - `cartoon`: traço grosso, cores chapadas e personagem expressivo via `automacao/cartoon/cartoon.mjs` (sem SFX — áudio limpo nativo).
5. **Preview obrigatório para aprovação** antes do render final; áudio externo limpo e sincronizado por `cues.json`.
6. **Gate de revisão** (Revisor em modelo diferente do gerador) antes de publicar.
7. **Publicação**: YouTube via API OAuth; Instagram e TikTok via pacote manual (`--manual`).
8. **L2/L3**: orquestrador multi-modelo com **busca web real no Espião**, **Revisor em provedor diferente do gerador**, **loop automático de correção após REPROVADO**, geração opcional de voz e consolidação de métricas.

## Requisitos
- Python 3.10+ (`pip install -r automacao/requirements.txt`)
- Node 18+ e `ffmpeg`
- `playwright-core` (usado por **collage** e **cartoon**): `npm install` na raiz. A skill `collage-motion` já vem incluída em `vendor/collage-motion/` — não precisa baixar nada externo (opcionalmente `COLLAGE_SKILL_DIR` aponta para outra instalação).

## Início rápido

```powershell
# 1) Instalar dependências (Python + Node/playwright-core)
python -m pip install -r automacao/requirements.txt
npm install
node vendor/collage-motion/scripts/collage.mjs doctor

# 2) Configurar (sem segredos no repositório)
copy .env.example .env
# preencha OPENAI_API_KEY / ANTHROPIC_API_KEY e PAGE_URL no .env

# 3) Criar uma pauta e preencher pesquisa.md + saidas/roteiro.json
python automacao/nova_pauta.py --slug "001-meu-tema" --titulo "Meu tema"

# 4) Escolher estilo + formato e gerar ate o PREVIEW (para antes)
python automacao/pipeline_s2.py --project ../projetos/001-meu-tema --style cartoon --format 9:16
# ou: --style collage --format 16:9

# 5) Aprovar roteiro falado + preview, depois render final
python automacao/pipeline_s2.py --project ../projetos/001-meu-tema --final --approved-preview

# 6) Voz (opcional) + sincronizacao
python automacao/gerar_voz.py --project ../projetos/001-meu-tema --dry-run
python automacao/audio_sync.py --project ../projetos/001-meu-tema --voice animacao/audio/voice.mp3
```

### YouTube 16:9 (longo)
No `roteiro.json`, informe `"formato": "16:9"` e `"seconds_per_slide": 5` (ou `duracao_s` por slide). Exemplo em `examples/youtube-16x9/roteiro.json`.

```powershell
python automacao/pipeline_s2.py --project ../examples/youtube-16x9 --style cartoon --format 16:9
```

## Estrutura
- `agentes/` — 15 contratos `agent.md` + `checklist.md` (via `_template-agente.md`)
- `skills/` — SOPs reutilizáveis (inclui `arquitetura-video-animado-ia.md`)
- `playbooks/` — fluxos ponta a ponta (A, B, C, D e L3)
- `config/` — `perfil.yaml` (nicho), `modelos.yaml`, `pipelines.yaml`, `perfis/`
- `contexto/` — fonte da verdade (marca, ICP, oferta, guardrails, fontes); perfis de exemplo em `config/perfis/`
- `templates/` — brief, saídas, `roteiro-falado.md`, `storyboard.json`
- `automacao/` — scripts L1/L2/L3, `cartoon/`, `CONTRATO-API.md`
- `projetos/_modelo/` — modelo de pasta por pauta; `examples/` — exemplos prontos

## Regras de ouro
1. **Fato relevante exige fonte** (link + data) — `contexto/guardrails.md`.
2. **Revisor obrigatório** (`aprovacao.md = APROVADO`), em modelo diferente do gerador.
3. **Nada publica sem roteiro falado + preview aprovados.**
4. **Promessa do vídeo = entrega no destino do CTA.**
5. **Sem impersonação**: cast próprio, nunca retrato de pessoa real sem autorização; conteúdo sintético rotulado quando necessário.

## Publicação
A aprovação exige uma linha `Status: APROVADO` e vale só para o conteúdo revisado (`aprovacao.lock.json`).
Se roteiro, textos ou vídeo mudarem (inclusive o primeiro render), rode o Revisor de novo
(`python automacao/orquestrador.py --project <pauta> --agent revisor --backend claude-cli`)
ou, depois de revisar você mesmo, `python automacao/gate.py --project <pauta> --aprovar`.
Testes: `python -m unittest discover -s tests`.

| Canal | Modo |
|---|---|
| YouTube | API OAuth (`client_secret.json` local, ignorado pelo git) → `python automacao/pipeline.py --project ../projetos/<slug> --publicar youtube` |
| Instagram | Upload manual → `python automacao/publicar_api.py --project ../projetos/<slug> --manual` |
| TikTok | Upload manual → mesmo pacote |

Ver `automacao/CONTRATO-API.md`. Nunca commitar `.env`, `client_secret*.json` ou `youtube_token.json`.

## Instalar como skill no Claude (ativa os 15 agentes)
A skill `content-agents` já vem pronta em `skill/SKILL.md`, com os 15 mini agentes como **custom agents do Claude** (`.claude/agents.json`) e o slash command `/agencia`.

```powershell
powershell -ExecutionPolicy Bypass -File automacao/instalar_skill_claude.ps1
```

Isso instala em `~/.claude/skills/content-agents/` e `~/.claude/commands/agencia.md`. **Não precisa de `ANTHROPIC_API_KEY`**: usa a conta Claude logada no Claude Code.

```powershell
# Rodar os 15 agentes em uma pauta (com busca web e loop de revisao)
powershell -ExecutionPolicy Bypass -File automacao/rodar-claude.ps1 -Projeto ../projetos/001-meu-tema -Pipeline FULL -WebSearch
# ou, dentro do Claude Code:
# /agencia ../projetos/001-meu-tema
```

O gerador roda em `sonnet` e o Revisor em `opus` (modelo diferente); se reprovar, o agente `responsavel:` é reexecutado com o feedback e reenviado ao Revisor.

## Outros provedores (OpenCode / Codex)
O repositório também traz `SKILL.md`, `AGENTS.md` e `CLAUDE.md` na raiz:

```powershell
# OpenCode
git clone https://github.com/devgomes1x/content-agents.git "$HOME\.config\opencode\skills\content-agents"

# Codex / agentes de código
# mantenha AGENTS.md na raiz do workspace
```

Configure `COLLAGE_SKILL_DIR` se usar `--style collage` e copie `.env.example` para `.env` quando usar chaves de API.

## Licença
MIT — veja `LICENSE`.
