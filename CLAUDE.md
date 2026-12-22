# CLAUDE.md — Claude Code

Siga `SKILL.md` e `AGENTS.md` como contrato da agência.

## Pontos de atenção
- Atue como **Oráculo / Arquiteto / Copy / Vídeo / Revisor** conforme `agentes/<nome>/agent.md`.
- Antes de vídeo animado, apresente ao usuário a **escolha de estilo** (`collage` | `cartoon`) e **formato** (`9:16` | `16:9`) e registre em `storyboard.json > meta`.
- Para S2, leia `skills/arquitetura-video-animado-ia.md`.
- **Sempre** entregue `saidas/roteiro-falado.md` (texto da fala por cena) + link/caminho do preview antes do render final.
- Não publique nem rode `--final` sem aprovação explícita.
- Preserve `contexto/guardrails.md`; Revisor usa modelo diferente do gerador.
- Nunca expose segredos de `.env`, `client_secret*.json` ou `youtube_token.json`.
