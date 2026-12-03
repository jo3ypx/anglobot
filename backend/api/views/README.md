# `api/views/`

Endpoints da API, uma pasta por domínio. As views lêem o pedido, validam-no com
um serializer e chamam um selector ou um service; não contêm regras de negócio.

O mapa completo de rotas está em `api/urls.py`, incluído a partir de
`config/urls.py` em `/api/`.

| Pasta / ficheiro | Endpoints |
|---|---|
| `account/` | Registo, verificação de email, password, perfil, username, tokens, logout, 2FA e relato de problemas. |
| `chat/` | `POST /api/chat/`, transcrição de voz e os temas e sugestões do free talk. |
| `curriculum/` | Roadmap, detalhe de unidade e conteúdo de step. |
| `exam/` | Exame de nível e o media do exame (`exam_media.py`). |
| `lesson/` | Turno de lição (`POST /api/lesson/script/`) e o conteúdo de um step concluído. |
| `placement/` | Teste de nivelamento: começar, responder, tempo esgotado, abandonar. |
| `practice/` | Banco de exercícios, fichas de referência, secções guardadas, sugestões e tópicos. |
| `progress_check/` | Progress Check, com a mesma forma de endpoints do exame. |
| `system/` | Feature flags. |
| `translation/`, `tts/` | Tradução e síntese de fala. |
| `user/` | Progresso, relógio de estudo, indicadores do perfil, palavras guardadas, gravações e interesses. |
| `roadmap_media.py` | Serve o áudio e as imagens do roadmap. |
| `analytics_dashboard.py` | Painel de KPIs em `/admin/analytics/`, restrito a contas de equipa. |

## Erros

As views não apanham excepções: `ApplicationError` e os erros de validação
seguem para o exception handler central (`core/exception_handlers.py`), que
devolve sempre `{"message", "code", "extra"}`. As poucas respostas de erro
construídas directamente (limite de pedidos, hCaptcha) usam `error_payload`,
o mesmo formato.

## Limites de pedidos

Cada endpoint sensível tem a sua classe de throttle com um scope próprio,
definido em `config/settings/rest_framework.py`: `register`, `password_reset`,
`two_factor_verify`, `check_username`, `bug_report`, `chat`, `lesson`,
`chat_transcribe`, `study_ping`, `saved_sections`, `tts`, `translate`,
`exam_media` e `roadmap_media`.

`chat` (30/min) e `lesson` (60/min) são contadores **separados**: um turno de
lição não gasta o limite do free talk.

## Media

`exam_media.py` e `roadmap_media.py` **não exigem autenticação**, por uma razão
técnica: uma tag `<audio src=...>` ou `<img src=...>` não envia o cabeçalho
`Authorization`. Em troca:

- só servem extensões de media conhecidas, e devolvem 404 a tudo o resto — a
  pasta servida é a mesma que contém os ficheiros `.txt` com as respostas;
- verificam que o caminho resolvido continua dentro da pasta, contra `..` e
  symlinks;
- têm limite de pedidos por IP, que dificulta varrer o conteúdo sem o impedir.

Em produção o ficheiro é entregue pelo nginx através de `X-Accel-Redirect`: a
decisão de servir continua a ser tomada aqui, no Django.
