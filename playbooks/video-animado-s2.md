# Playbook: Vídeo Animado S2 (collage | cartoon; 9:16 | 16:9)

Objetivo: produzir vídeo animado com identidade própria, **sem API paga de imagem**, com roteiro falado e preview enviados ao usuário antes do final. Serve para qualquer nicho e para Reels/TikTok/Shorts ou YouTube.

## Quando usar
- Pauta com dados/datas/processo que se beneficia de movimento e personagem da casa.
- Sem foto real de evento/pessoa (risco factual/legal).

## Fluxo
1. **Espião** → `pesquisa.md` (fatos + fontes).
2. **Oráculo** → `estrategia.md` (ângulo, promessa, CTA).
3. **Vídeo** → `saidas/roteiro.json` (slides, narração, fontes, alertas; opcional `formato` e `seconds_per_slide`).
4. **Arquiteto** → escolhe S2 e **apresenta ao usuário antes de produzir**:
   - estilo: `collage` (paper-cutout, rasgo de papel, SFX) ou `cartoon` (traço grosso, cores chapadas, áudio limpo);
   - formato: `9:16` (social) ou `16:9` (YouTube).
   Registra em `storyboard.json > meta`.
5. **Dev (L1)** → comando único gera tudo até o preview e **para**:
   ```powershell
   python automacao/pipeline_s2.py --project ../projetos/<slug> --style collage --format 9:16
   # ou --style cartoon --format 16:9
   ```
6. **Usuário** → recebe no chat `saidas/roteiro-falado.md` + onde assistir ao preview; aprova ou pede ajustes.
7. **Dev (L1)** → somente após aprovação:
   ```powershell
   python automacao/pipeline_s2.py --project ../projetos/<slug> --final --approved-preview
   ```
8. **Áudio externo** → limpar ruídos, gravar/gerar voz e sincronizar:
   ```powershell
   python automacao/audio_sync.py --project ../projetos/<slug> --voice animacao/audio/voice.mp3
   ```
9. **Revisor** → factual, guardrails, visual/safe zones, fala × legenda, promessa × página → `aprovacao.md = APROVADO`.
10. **Social Media / publicação** → pacote com UTM; YouTube via OAuth, Instagram/TikTok manuais (gate obrigatório).

## Gates (nunca pular)
- `check` sem warnings antes de qualquer render.
- Roteiro falado + preview antes do final.
- `aprovacao.md = APROVADO` antes de publicar; Revisor em modelo diferente do gerador.
- Cast sem retrato de pessoa real; cenas sintéticas rotuladas; SFX removíveis.
