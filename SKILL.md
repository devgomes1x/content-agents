# Skill: Agência de Vídeo IA (Mini Agentes)

## O que é
Sistema de produção de vídeo para **qualquer nicho**, com **15 mini agentes**, 4 pipelines e automação local (sem API paga de imagem). Formatos: **9:16** (Reels/TikTok/Shorts) e **16:9** (YouTube). Estilos animados: **collage** e **cartoon**.

## Quando usar
- Criar/executar pauta de vídeo curto ou longo, página de destino ou resposta de engajamento.
- Gerar vídeo animado em paper-cutout (`collage-motion`) ou cartoon (`cartoon.mjs`).
- Evoluir agentes, skills, modelos ou pipelines.

## Regras de ouro (nunca pular)
1. **Fato relevante exige fonte** (link + data) — `contexto/guardrails.md`.
2. **Revisor obrigatório**: `aprovacao.md = APROVADO` antes de publicar; revisor em modelo diferente do gerador.
3. **Todo vídeo entrega `saidas/roteiro-falado.md` + preview antes do render final.**
4. **Áudio externo**: preview sem voz (SFX removíveis no collage; cartoon já limpo); voz gravada/gerada e sincronizada via `cues.json`.
5. **Promessa do vídeo = entrega no destino do CTA**; UTM/link reais.
6. **Sem impersonação**: cast próprio, nunca retrato de pessoa real sem autorização; cenas sintéticas rotuladas.
7. **Segredos fora do git**: `.env`, `client_secret*.json`, `youtube_token.json`.

## Mapa
- `agentes/` — 15 contratos + checklists (`_template-agente.md`)
- `skills/` — SOPs (`arquitetura-video-animado-ia.md`, `roteiro-reels.md`, `checklist-factual.md`, ...)
- `playbooks/` — A, B, C, D, L3
- `config/` — `perfil.yaml`, `modelos.yaml`, `pipelines.yaml`, `perfis/`
- `contexto/` — fonte da verdade (exemplo nicho-político em `contexto/exemplos/minuto-publico/`)
- `templates/` — brief, saídas, `roteiro-falado.md`, `storyboard.json`
- `automacao/` — L1/L2/L3 + `cartoon/` + `CONTRATO-API.md`
- `projetos/_modelo/`, `examples/`

## Comandos rápidos
```powershell
python automacao/nova_pauta.py --slug "001-meu-tema" --titulo "Meu tema"
python automacao/pipeline_s2.py --project ../projetos/001-meu-tema --style collage --format 9:16
python automacao/pipeline_s2.py --project ../projetos/001-meu-tema --style cartoon --format 16:9
python automacao/pipeline_s2.py --project ../projetos/001-meu-tema --final --approved-preview
python automacao/audio_sync.py --project ../projetos/001-meu-tema --voice animacao/audio/voice.mp3
python automacao/orquestrador.py --project ../projetos/001-meu-tema --pipeline D --dry-run
python automacao/publicar_api.py --project ../projetos/001-meu-tema --manual
python automacao/metricas.py
```

## Fluxo D (animado)
`Espião → Oráculo → Vídeo (roteiro.json + roteiro-falado.md) → Arquiteto (estilo + formato + storyboard.json) → Imagem → Dev (still → sheet → animatic → preview) → usuário aprova → Dev (final) → voz externa sincronizada → Revisor → Social Media → publicação`

## Entregas por pauta
`brief.md`, `pesquisa.md`, `estrategia.md`, `aprovacao.md`, `metricas.md`,
`saidas/{roteiro.json,roteiro-falado.md,storyboard.json,copy.md,publicacao.md,video-animado.mp4}`,
`animacao/` (S2) ou `saidas/video.mp4` (S0).

## Modo sem API / com API
- Sem API: `orquestrador.py --dry-run` gera prompts prontos para Claude/ChatGPT/Codex; render local; publicação manual.
- Com API: `.env` conforme `.env.example`; orquestrador chama modelos, `gerar_voz.py` + `audio_sync.py` para voz, `pipeline.py --publicar youtube` (OAuth) e `publicar_api.py --manual` (Instagram/TikTok), `metricas.py` fecha o loop.
