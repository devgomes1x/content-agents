# Skill: Arquitetura de Vídeo Animado com IA

## Quando usar
- Planejar ou produzir vídeo animado com IA (motion graphics, personagens, cenas, legendas dinâmicas, avatar, B-roll gerado).
- Escolher o formato de animação certo para uma pauta (custo, velocidade, qualidade, risco).
- Definir o pipeline "roteiro -> storyboard -> assets -> animação -> narração -> legendagem -> render -> revisão".
- Evoluir o pipeline atual (slides estáticos + ffmpeg) para animação real.

## Quando NÃO usar
- Vídeo estático simples de slides (use o pipeline atual de `automacao/gerar_video.py`).
- Roteiro editorial (use `skills/roteiro-reels.md` + agente Vídeo).
- Publicação/agenda (use agente Social Media).

## Inputs obrigatórios
- Objetivo do vídeo (views da página / awareness / explicação).
- Roteiro aprovado (ou `roteiro.json`).
- Duração alvo (15s / 30s / 45s / 60s).
- Canal/formato: 9:16 (Reels/TikTok/Shorts) ou 16:9 (YouTube).
- Orçamento de produção: `zero` | `baixo` | `médio`.
- Nível de animação desejado: `slide+motion` | `paper-cutout` | `motion graphics` | `avatar` | `cenas IA`.
- Restrições: marca, guardrails do perfil, direitos de imagem/voz, prazo.

## Contexto obrigatório (ler antes)
- `contexto/guardrails.md`
- `contexto/marca.md`
- `agentes/video/agent.md`
- `agentes/revisor/agent.md`
- `automacao/README.md` e `automacao/config.yaml`

## Princípio de arquitetura
Escolher o **menor nível de complexidade** que entrega o objetivo.
- Se o fato é forte e o prazo é curto: `slide+motion`.
- Se precisa explicar processo/dado com personalidade e sem API: `paper-cutout` (`collage-motion`).
- Se precisa explicar processo/dado com template de código: `motion graphics`.
- Se precisa de "rosto" apresentando: `avatar` (com consentimento/licença).
- Se precisa de cena ilustrativa: `cenas IA` (apenas ilustrativa, nunca como prova de fato real).

## Escolha de estilo (ANTES de fazer o vídeo)
Sempre apresentar ao usuário as **duas opções de estilo S2** e registrar a escolha em `storyboard.json > meta.estilo`:

| Estilo | Comando `--style` | Look | Motor | when usar |
|---|---|---|---|---|
| **Collage (paper-cutout)** | `collage` | Papel recortado, textura de grão, borda rasgada entre cenas, letras de resgate, 12 desenhos/s + SFX de papel | `collage-motion` | estética artesanal/tátil, narrativas com rasgo de folha, som de papel |
| **Cartoon (traço grosso)** | `cartoon` | Cores chapadas, contorno preto grosso, personagem expressivo (piscar/bob), pop de entrada, sem SFX (áudio limpo nativo) | `automacao/cartoon/cartoon.mjs` | explicações econômicas/didáticas, tom mais leve e moderno, áudio limpo para dublagem |

Regra: **não começar o render sem o usuário escolher o estilo**. Ambos usam o mesmo `roteiro.json`, o mesmo `roteiro-falado.md`, as mesmas safe zones e o mesmo gate de preview + Revisor.

## Matriz de decisão (escolher 1)

| Nível | Quando usar | Stack base | Custo/tempo | Risco |
|---|---|---|---|---|
| S0 Slide estático (atual) | diário, notícia rápida | Pillow + ffmpeg | mínimo | baixo |
| S1 Slide + motion | aumentar retenção sem refazer pipeline | ffmpeg (zoompan), CapCut/Remotion | baixo | baixo |
| S2 Paper-cutout stop-motion | explicar datas/dados/processo com identidade forte, **sem API e sem custo** | skill `collage-motion` (SVG/JSON + Chromium + ffmpeg) | baixo | baixo |
| S2b Motion graphics | explicar dados/fluxo/cronologia em template versionado | Remotion/After Effects/CapCut templates | médio | baixo |
| S3 Avatar falante | apresentador(a) virtual | HeyGen/D-ID/Synthesia + ffmpeg | médio | médio (voz/imagem) |
| S4 Cenas geradas por IA | capa dramática, B-roll ilustrativo | Runway/Pika/Luma/Sora/Veo + ffmpeg | médio/alto | alto (factual/artefatos) |

Regra: para conteúdo tema factual, padrão = **S1 ou S2**. S3/S4 só com rótulo claro de ilustração e revisão reforçada.

## Pipeline de produção (ponta a ponta)

1. **Brief & fato** (Espião/Oráculo)
   - Confirma fato, fonte, ângulo, promessa e CTA.
2. **Roteiro animado** (Vídeo)
   - Quebra em cenas de 2-4s; cada cena = 1 ideia.
3. **Storyboard** (Arquiteto/Vídeo)
   - Para cada cena: visual, texto na tela, narração, motion, duração, asset.
4. **Geração de assets** (Imagem/Dev)
   - Fundo, ícones, fotos licenciadas, B-roll IA (se S4), trilha/SFX.
5. **Narração** (Vídeo/Dev)
   - TTS ou voz gravada; gerar `voz.mp3` e timestamps.
6. **Animação/render** (Dev)
   - Compor cenas, transições, legendas queimadas; safe zones em 9:16, margens simples em 16:9.
7. **Revisão** (Revisor)
   - Factual, guardrails, legibilidade, promessa=entrega.
8. **Empacote** (Social Media)
   - legenda, capa, UTM, versão por canal.

## Especificação do storyboard (artefato obrigatório)
Salvar em `projetos/<pauta>/saidas/storyboard.json`.

```json
{
  "meta": {
    "projeto": "<slug>",
    "formato": "9:16",
    "duracao_alvo_s": 38,
    "nivel_animacao": "S1|S2|S2b|S3|S4",
    "fps": 30,
    "resolucao": [1080, 1920]
  },
  "cenas": [
    {
      "id": "cena_01",
      "duracao_s": 3,
      "objetivo": "hook",
      "narracao": "...",
      "texto_tela": "... (max 10 palavras)",
      "visual": "tipo de fundo/asset",
      "motion": "zoom-in leve | slide-left | cut | ken-burns | lower-third",
      "asset": "assets/cena_01.png",
      "sfx": "whoosh opcional",
      "fonte_visivel": "fonte oficial (se dado)"
    }
  ],
  "audio": {
    "voz": "voz.mp3",
    "musica": "trilha.mp3 (opcional, -18dB sob voz)",
    "legendas": "burned-in"
  },
  "cta": {
    "texto": "Veja a tabela completa na página",
    "destino": "link na bio / UTM"
  }
}
```

## Padrões de animação (seguro e rápido)
- **Hook (0-2s):** texto grande + movimento rápido (zoom-in 5% ou slide).
- **Contexto (2-8s):** lower-third + ícone; corte a cada 2-3s.
- **Dado-chave:** número destacado em cor de destaque (`accent_color`), animação de contagem só se o número for exato.
- **CTA final (3-4s):** seta/legenda "link na bio" + promessa clara.
- **Safe area:** manter texto central (margens 120px laterais, 220px topo/base).
- **Ritmo:** 1 cena = 1 ideia; sem parede de texto; máx. 2 linhas por tela.
- **Legendas:** sempre queimadas (acessibilidade + mudo no feed).

## Stack recomendada (por nível)

### S0/S1 (padrão, sem API obrigatória)
- `Pillow` para frames/cards.
- `ffmpeg` para Ken Burns (`zoompan`), concat, mix de áudio, legendas.
- Evolução do `automacao/gerar_video.py`: adicionar modo `--motion kenburns`.

### S2 — Paper-cutout stop-motion (`collage-motion`, recomendado para S2)
Skill local: `$HOME/.claude/skills/collage-motion (ou COLLAGE_SKILL_DIR)`. Roda com Node + Playwright Chromium + ffmpeg, **sem API paga e sem gerar imagem/voz externa**. Tudo é papel recortado: mosaic de fundo, borda rasgada, sombra curta, letras de resgate, legendas em tiras, 12 desenhos por segundo e rasgo de folha entre cenas.

**Vantagem para a agência:** identidade visual própria e consistente (personagem-da-casa, cores da marca), artefatos versionados em texto (JSON/MJS),Sem risco de foto falsa de evento real, efeitos sonoros de papel embutidos, narração opcional (`sound.narration`).

**Automação L1 (comando único até o preview):**
```powershell
python automacao/nova_pauta.py --slug "003-meu-tema" --titulo "Meu tema"
python automacao/pipeline_s2.py --project ../projetos/001-meu-tema --style collage --format 9:16
python automacao/pipeline_s2.py --project ../projetos/001-meu-tema --style cartoon --format 16:9
python automacao/pipeline_s2.py --project ../projetos/003-meu-tema --final --approved-preview
python automacao/audio_sync.py --project ../projetos/003-meu-tema --voice animacao/audio/voice.mp3
```
Gera storyboard, `roteiro-falado.md`, scene, still, sheet, animatic, cues e preview; **para** no preview para aprovação. Edite `animacao/scenes/<slug>/scene.mjs` livremente (re-executar preserva edições; `--force-generate` recria).

**Ordem de trabalho (barato -> caro, nunca pular):**
1. `collage doctor` (uma vez) e `collage init` na pasta `projetos/<pauta>/animacao/`.
2. **Ainda:** `stills/<nome>.json` -> `collage check stills/<nome>.json` -> `collage frame stills/<nome>.json` -> abrir `out/<nome>.png`.
3. **Contact sheet:** `scenes/<nome>/scene.mjs` -> `collage check <nome>` -> `collage film <nome> --sheet --every 0.5` -> abrir `out/<nome>-sheet.jpg`.
4. **Animatic:** `collage film <nome> --animatic` (ritmo vs narração).
5. **Preview:** `collage film <nome> --mp4` (540x960).
6. **Final:** `collage film <nome> --mp4 --final` (1080x1920) só após o preview aprovado.

**Regras obrigatórias do S2:**
- Sem `warning:` em `collage check` antes de mostrar qualquer saída.
- Legendas sempre com `place: "title" | "caption-2" | "caption"` (safe zones dos apps; `margins: "ads"` para tráfego pago).
- 1 ideia por cena, 2-4s, cores de fundo alternadas, câmera com push lento em todo plano que segura.
- Personagens vêm de `characters.json` (cast próprio da marca, nunca retrato de pessoa real/tema); nunca desenhar pessoa como `art`.
- Arte da biblioteca + `art/*.svg` próprio; sem imagem gerada externa misturada.
- Narração é arquivo próprio (`audio/voice.mp3`, TTS licenciado ou voz gravada); o motor não gera voz.
- Adicionar `out/` e `.collage-cache/` ao `.gitignore`.
- **Dica operacional (Windows/OneDrive):** se `collage film` estourar timeout ao carregar `stage-*.html` dentro de pasta sincronizada do OneDrive, copie a pasta `animacao/` para um caminho local (ex.: `%LOCALAPPDATA%\Temp\opencode\inss-animacao`), rode o render lá e copie `out/<nome>-final.mp4` de volta para `projetos/<pauta>/saidas/video.mp4`.

**Piloto implementado:** `projetos/002-calendario-beneficios-inss-2027/animacao/` (6 cenas, 19.3s, cast `apresentadora`, baseado em `saidas/roteiro.json`, sem narração).

### S2b (motion graphics em código)
- `Remotion` (React) para templates versionados por código (bom com agente Dev/Codex).
- Alternativa no-code: CapCut templates + troca de texto/asset.

### S3 (avatar)
- Somente com voz/imagem licenciada ou sintética autorizada.
- Exigir disclosure quando plataforma/política pedir conteúdo sintético.
- Nunca simular pessoa real/tema sem autorização explícita.

### S4 (cenas IA)
- Usar como B-roll ilustrativo; inserir rótulo "imagens ilustrativas" quando houver risco de confusão.
- Não gerar "provas" falsas (eventos, pessoas, documentos).
- Guardar prompt + modelo + seed (rastreabilidade).

## Contrato com automação (Dev)
Arquivos esperados por pauta:
- `saidas/roteiro.json` (já existe) — fonte da narração/slides.
- `saidas/storyboard.json` (novo) — fonte da animação.
- `animacao/` (S2) ou `assets/` (S1/S2b/S3/S4) — fontes do render.
- `saidas/video.mp4` — render final.

Convenção de comando (alvo):
```powershell
python automacao/pipeline.py --project ../projetos/<pauta> --render-video --mode motion --no-audio
```

## Critérios de aceite
- [ ] Roteiro aprovado e factual antes de animar.
- [ ] Storyboard cena-a-cena com duração, texto, motion e asset.
- [ ] Formato 9:16 ou 16:9, legível em mobile/TV, área segura respeitada.
- [ ] Áudio normalizado e legenda sincronizada (ou modo sem narração declarado).
- [ ] CTA para página visível no final.
- [ ] Sem imagem/cena que falsifique evento real.
- [ ] Revisão (Revisor) aprovada; `aprovacao.md` = APROVADO antes de publicar.

## Riscos e controles
- **Risco factual/visual:** cena IA confundida com real -> usar S1/S2; rotular ilustração.
- **Risco de direito autoral:** música/imagem sem licença -> usar biblioteca licenciada / arte de papel.
- **Risco de voz sintética:** impersonação -> só voz autorizada/genérica com disclosure.
- **Risco de retenção baixa:** texto demais -> 1 ideia/cena, cortes a cada 2-3s.

## Regra de aprovação (sempre)
**Sempre enviar (1) o roteiro falado e (2) o preview do vídeo ao usuário antes do render final e da aprovação de teste.**
- **Roteiro falado:** arquivo `saidas/roteiro-falado.md` com a fala exata por cena (tempo de início/fim), versão corrida para TTS/estúdio, tom de voz, e instruções de limpeza/sincronização de áudio. Colar o texto da fala na resposta ao usuário.
- **Preview:** arquivo `out/<nome>-preview.mp4` (540x960) com caminho/link clicável (no OpenCode, abrir com `browser.tabs.open({ path })` para reproduzir no painel).
- Mostrar também a still (`out/<nome>.png`) e o contact sheet (`out/<nome>-sheet.jpg`) quando houver mudança visual.
- **Áudio é produzido externamente:** o vídeo de teste sai **sem voz** (apenas SFX de papel, removíveis com `sound: { effects: 0 }` ou `--silent`); a voz limpa será gravada/gerada e sincronizada depois via `out/<nome>-cues.json` + `sound.narration` / `at: "word:<palavra>"`.
- Só rodar `--mp4 --final` depois que o usuário aprovar o preview e o roteiro falado.
- Em toda entrega de vídeo, informar explicitamente: **roteiro falado**, **onde assistir ao preview**, **status de revisão** e **bloqueios de publicação**.

## Handoffs
- Recebe de: Oráculo (ângulo), Vídeo (roteiro), Imagem (assets), Espião (fatos).
- Entrega para: Dev (render), Revisor (checagem), Social Media (publicação); preview -> usuário (aprovação de teste).
