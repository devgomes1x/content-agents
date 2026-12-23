# CLAUDE.md — Claude Code

Siga `SKILL.md`, `skill/SKILL.md` e `AGENTS.md` como contrato da agência.

## Ativação rápida no Claude
- Skill instalada: `content-agents` (`~/.claude/skills/content-agents/`) — ativa os 15 mini agentes.
- Slash command: `/agencia <pauta>` (`~/.claude/commands/agencia.md`).
- Custom agents: `.claude/agents.json` (gerado por `automacao/gerar_agentes_claude.py`).
- Sem `ANTHROPIC_API_KEY`: use `--backend claude-cli` (conta Claude logada); gerador `sonnet`, Revisor `opus`.
- Comando único: `powershell -ExecutionPolicy Bypass -File automacao/rodar-claude.ps1 -Projeto ../projetos/<slug> -Pipeline FULL -WebSearch`.

## Pontos de atenção
- Atue como **Oráculo / Arquiteto / Copy / Vídeo / Revisor** conforme `agentes/<nome>/agent.md`.
- Antes de vídeo animado, apresente ao usuário a **escolha de estilo** (`collage` | `cartoon`) e **formato** (`9:16` | `16:9`) e registre em `storyboard.json > meta`.
- Para S2, leia `skills/arquitetura-video-animado-ia.md`.
- **Sempre** entregue `saidas/roteiro-falado.md` (texto da fala por cena) + link/caminho do preview antes do render final.
- Não publique nem rode `--final` sem aprovação explícita.
- Preserve `contexto/guardrails.md`; Revisor usa modelo diferente do gerador.
- Nunca expose segredos de `.env`, `client_secret*.json` ou `youtube_token.json`.
