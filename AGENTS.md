# AGENTS.md — Codex / agentes de código

Raiz da agência: leia `SKILL.md` primeiro.

## Mapa de execução
- **Contratos:** `agentes/<nome>/agent.md` + `checklist.md` (15 agentes).
- **Perfil do nicho:** `config/perfil.yaml` (ou `CONFIG_PERFIL=config/perfis/<nome>.yaml`).
- **Modelos:** `config/modelos.yaml`. **Fluxos:** `config/pipelines.yaml` (A, B, C, D; 9:16 e 16:9).
- **SOPs:** `skills/`. **Playbooks:** `playbooks/`. **Fonte da verdade:** `contexto/` (`guardrails.md`).

## Regras obrigatórias
1. Nenhum conteúdo publica sem `aprovacao.md = APROVADO` e Revisor em modelo diferente do gerador.
2. Fato relevante exige fonte (link + data); `contexto/guardrails.md` vale para todos.
3. Toda entrega de vídeo inclui `saidas/roteiro-falado.md` + preview antes do final.
4. Áudio de voz é externo: preview sem voz; SFX removíveis; sincronizar via `cues.json`.
5. YouTube = API OAuth; Instagram/TikTok = upload manual (`publicar_api.py --manual`).

## Comandos (da raiz do repositório)
```powershell
python automacao/nova_pauta.py --slug "001-meu-tema" --titulo "Meu tema"
python automacao/pipeline_s2.py --project ../projetos/001-meu-tema --style collage --format 9:16
python automacao/pipeline_s2.py --project ../projetos/001-meu-tema --final --approved-preview
python automacao/audio_sync.py --project ../projetos/001-meu-tema --voice animacao/audio/voice.mp3
python automacao/orquestrador.py --project ../projetos/001-meu-tema --pipeline D --dry-run
python automacao/publicar_api.py --project ../projetos/001-meu-tema --manual
python automacao/metricas.py
```

## Convenções
- Python 3, UTF-8, sem segredos hardcoded (`.env` / variáveis de ambiente).
- Artefatos por pauta em `projetos/<NNN-slug>/`; saídas em `saidas/`, fontes S2 em `animacao/`.
- `out/` e `.collage-cache/` ignorados; nunca editar a skill `collage-motion`.
