# Roteiro Falado (narração) — {{TITULO}}

- **Projeto:** {{SLUG}}
- **Voz:** {{VOZ}}
- **Duração do vídeo:** {{DURACAO}}s ({{N_CENAS}} cenas)
- **Palavras:** {{N_PALAVRAS}} (~{{WPS}} palavras/s)
- **Fatos:** ver `saidas/roteiro.json` (fontes em `pesquisa.md`). Não inventar dados nem alterar datas.
- **Áudio atual do vídeo:** sem voz (somente SFX de papel removíveis); a narração será produzida e sincronizada depois.

## Fala por cena (para gravar / TTS)

| Cena | Tempo | Fala (texto exato a falar) |
|---|---|---|
{{TABELA_CENAS}}

### Versão corrida (copiar para TTS / estúdio)
> {{VERSAO_CORRIDA}}

## Produção e sincronização do áudio
1. **Limpar ruídos de fundo:** gerar base sem efeitos (`python automacao/audio_sync.py --project <pauta>` ou `--silent` / `sound: { effects: 0 }`).
2. **Gravar ou gerar a voz:** salvar em `animacao/audio/voice.mp3` (TTS licenciado ou gravação própria); cortar respirações/ruídos e normalizar ~ -14 LUFS.
3. **Sincronizar:** usar os tempos da tabela acima + `animacao/out/<slug>-cues.json` + `saidas/storyboard.json`. Ligar `sound: { narration: "audio/voice.mp3" }` e, se desejado, trocar `at` por `at: "word:<palavra>"`.
4. **Revisão final:** conferir fala × legenda na tela e promessa × página.

## Status
- [ ] Roteiro falado aprovado pelo usuário
- [ ] Preview aprovado pelo usuário
- [ ] Áudio limpo sincronizado
- [ ] `aprovacao.md` = APROVADO antes de publicar
