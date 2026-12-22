# Playbook: Operação Contínua (L2 + L3)

## L2 — Orquestrador multi-modelo
Monta prompts com `agentes/<agente>/agent.md` + `checklist.md` + `contexto/`, roteia Claude/ChatGPT/Codex por `config/modelos.yaml`, grava saídas e auditoria em `projetos/<pauta>/execucao.jsonl`.

```powershell
python automacao/orquestrador.py --project ../projetos/001-meu-tema --pipeline A --dry-run
python automacao/orquestrador.py --project ../projetos/001-meu-tema --agent espiao
python automacao/orquestrador.py --project ../projetos/001-meu-tema --pipeline D --to revisor
```

Gates: nunca publica; `social-media` exige `aprovacao.md = APROVADO`; Revisor usa modelo diferente do gerador.

## Voz + sincronização
```powershell
python automacao/gerar_voz.py --project ../projetos/001-meu-tema --dry-run
python automacao/gerar_voz.py --project ../projetos/001-meu-tema --provider openai
```
Extrai o texto de `saidas/roteiro-falado.md`, gera voz (OpenAI TTS ou ElevenLabs) e chama `audio_sync.py`.

## Publicação
```powershell
python automacao/pipeline.py --project ../projetos/001-meu-tema --publicar youtube   # API OAuth
python automacao/publicar_api.py --project ../projetos/001-meu-tema --manual        # Instagram/TikTok
```
Contrato em `automacao/CONTRATO-API.md`. Gate: `aprovacao.md = APROVADO`.

## L3 — Métricas e realimentação
```powershell
python automacao/metricas.py
```
Consolida `projetos/*/metricas.md` em `contexto/relatorio-metricas.md` e devolve aprendizados para Oráculo/Tráfego.

### Rotina diária sugerida
1. **Manhã:** Espião + Oráculo propõem 3 pautas (`--dry-run`) → você escolhe 1.
2. **Produção:** `pipeline_s2.py --style collage|cartoon --format 9:16|16:9` → **roteiro falado + preview** para aprovação → `--final` → voz → Revisor.
3. **Fim do dia:** preencher `metricas.md` da pauta publicada → `metricas.py`.
4. **Semanal:** Arquiteto lê `contexto/relatorio-metricas.md` e ajusta perfis/modelos/skills.

> Nunca agendar publicação automática sem o gate de revisão e a aprovação humana do preview.
