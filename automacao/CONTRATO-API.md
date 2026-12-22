# Contrato de Publicação (configurado)

## Matriz de canais
| Canal | Modo | Como publicar |
|---|---|---|
| **YouTube** | **API OAuth (automatizada)** | `client_secret.json` fixo na raiz da agencia; token gerado no 1º uso em `youtube_token.json`. Comando: `python automacao/pipeline.py --project ../projetos/<slug> --publicar youtube` |
| **Instagram** | **Upload manual** | `python automacao/publicar_api.py --project ../projetos/<slug> --manual` gera `saidas/pacote-manual.md` (legenda, hashtags, CTA, link) e você posta pelo app/site |
| **TikTok** | **Upload manual** | mesmo pacote manual; sem API key |

> Instagram e TikTok não usam API por decisão operacional (geração de chaves complexa). Nenhum segredo dessas plataformas é necessário.

## Gate obrigatório (todos os canais)
`projetos/<pauta>/aprovacao.md` deve conter `APROVADO` (Revisor em modelo diferente do gerador). `publicar_api.py` e `pipeline.py --publicar` bloqueiam se não houver aprovação.

## YouTube — primeira execução
1. `client_secret.json` já está na pasta `agencia-conteudo-politico/` (ignorado pelo `.gitignore`).
2. Na primeira publicação, o fluxo OAuth abre o navegador para autorizar a conta Google; o token fica em `youtube_token.json` (também ignorado).
3. `YOUTUBE_PRIVACY=private` por padrão no `.env` (mude para `unlisted` ou `public` quando quiser).

## Payload do adaptador (`publicar_api.py`)
`--dry-run` gera `saidas/pacote-publicacao.json` sem rede:
```json
{
  "projeto": "<slug>",
  "plataformas": ["youtube"],
  "video_path": "...\\saidas\\video-animado.mp4",
  "titulo": "...", "legenda": "...", "tags": ["..."],
  "cta": "...", "page_url": "...",
  "utm": { "source": "social", "medium": "video", "campaign": "<slug>" },
  "fontes_usadas": ["..."], "aprovacao": "APROVADO"
}
```
Se um dia você criar um endpoint próprio (`PUBLISH_API_URL`), o `publicar_api.py` faz `POST` JSON com `Authorization: Bearer <PUBLISH_API_TOKEN>`.
