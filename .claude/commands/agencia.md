---
description: Ativa os 15 mini agentes da Agência de Vídeo IA em uma pauta (Claude CLI, com busca web e loop de revisão)
argument-hint: "<caminho-da-pauta> [--pipeline FULL|A|D]"
---

Execute a agência de mini agentes na pauta `$ARGUMENTS`:

1. Gere/atualize `.claude/agents.json` com `python automacao/gerar_agentes_claude.py` (15 custom agents).
2. Rode todos os agentes no Claude (conta logada, sem `ANTHROPIC_API_KEY`):
   `python automacao/orquestrador.py --project $ARGUMENTS --pipeline FULL --backend claude-cli --web-search`
3. Respeite os gates: Revisor (`opus`) em modelo diferente do gerador (`sonnet`), loop `REPROVADO → responsável → Revisor`, e `social-media` só com `aprovacao.md = APROVADO`.
4. Antes do vídeo animado, pergunte ao usuário o estilo (`collage` | `cartoon`) e o formato (`9:16` | `16:9`), rode `pipeline_s2.py` e entregue `roteiro-falado.md` + preview para aprovação.
