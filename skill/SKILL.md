---
name: content-agents
description: "Ativa a agência de 15 mini agentes para criar vídeos animados (collage ou cartoon, 9:16 ou 16:9/YouTube), com pesquisa web, roteiro falado, preview para aprovação, áudio sincronizado e publicação. Use quando o usuário pedir para criar um vídeo, pauta, roteiro, rodar a agência, rodar mini agentes, ou publicar conteúdo no YouTube/Instagram/TikTok."
---

# Skill: content-agents (Agência de Vídeo IA)

Quando ativada, esta skill **executa os 15 mini agentes**, cada um com seu contrato (`agentes/<nome>/agent.md`), checklist e contexto, e depois aciona o motor de vídeo local.

## Regras que valem sempre
1. Fato relevante exige fonte (link + data) — `contexto/guardrails.md`.
2. Nenhuma publicação sem `aprovacao.md = APROVADO` e Revisor em **modelo diferente** do gerador (`sonnet` gera, `opus` revisa no backend `claude-cli`).
3. **Sempre entregar `saidas/roteiro-falado.md` + preview ao usuário antes do render final.**
4. Áudio de voz é externo: preview sem voz; limpar ruídos/SFX e sincronizar via `cues.json`.
5. Nunca inventar dado, citação ou fonte; se faltar input, declarar lacuna.
6. Nunca expor `.env`, `client_secret*.json` ou `youtube_token.json`.

## Como ativar todos os agentes (modo Claude CLI)
A conta Claude logada no Claude Code já é suficiente — **não precisa de `ANTHROPIC_API_KEY`**. Para renderizar vídeo, rode `npm install` uma vez na raiz (instala `playwright-core` usado por `vendor/collage-motion/` e por `cartoon.mjs`).

```powershell
# 1) gerar os 15 custom agents do Claude (.claude/agents.json)
python automacao/gerar_agentes_claude.py

# 2) rodar TODOS os 15 mini agentes em sequencia, com busca web e loop de revisao
python automacao/orquestrador.py --project ../projetos/<slug> --pipeline FULL --backend claude-cli --web-search
```

Ou, em uma linha:
```powershell
powershell -ExecutionPolicy Bypass -File automacao/rodar-claude.ps1 -Projeto ../projetos/<slug> -Pipeline FULL -WebSearch
```

Cada agente é chamado como **custom agent do Claude** (`claude -p --agents .claude/agents.json --agent <nome>`), grava seu artefato e registra `provider/model/output` em `projetos/<slug>/execucao.jsonl`. Se o Revisor (`opus`) reprovar, o agente `responsavel:` é reexecutado (`sonnet`) com o feedback e reenviado ao Revisor (até 2 vezes).

## Fluxo completo após os agentes
1. **Espião** → `pesquisa.md` (com fontes reais via `--web-search`).
2. **Oráculo / Marca / Copy Conteúdo / Vídeo / Arquiteto / Imagem / Copy Oferta / Página / Dev** → artefatos em `projetos/<slug>/`.
3. **Perguntar ao usuário** estilo (`collage` | `cartoon`) e formato (`9:16` | `16:9` YouTube) antes de renderizar.
4. **Dev (S2)** → `python automacao/pipeline_s2.py --project <slug> --style <estilo> --format <formato>` → gera `roteiro-falado.md`, `storyboard.json`, still, sheet, cues e **PARA no preview**.
5. **Enviar ao usuário** o texto do `roteiro-falado.md` + caminho/link do preview (no OpenCode: `browser.tabs.open({ path })`).
6. Após aprovação: `--final --approved-preview` → `audio_sync.py` (voz externa limpa) → Revisor → publicação:
   - YouTube: `pipeline.py --publicar youtube` (OAuth)
   - Instagram/TikTok: `publicar_api.py --manual`

## Atalho dentro do Claude Code
Slash command `/agencia ../projetos/<slug>` (instalado por `automacao/instalar_skill_claude.ps1`) executa o passo 2 automaticamente.
