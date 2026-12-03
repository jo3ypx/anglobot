# `api/views/exam/`

| Ficheiro | O que contém |
|---|---|
| `assessment.py` | Os endpoints do exame de nível e o histórico de exames e de Progress Checks do perfil. |
| `exam_media.py` | Serve o áudio e as imagens do exame (`/exam-media/<path>`). |

## Rotas de `assessment.py`

`POST /api/exam/{start,score-module,module,writing,speaking,complete,abandon,answers}/`,
`POST /api/exam/speaking/{transcribe,dialogue,transition,long-turn}/` e
`GET /api/exam/{availability,module-info,state,history}/`, mais
`GET /api/progress-check/history/`.

## Pontuação no servidor

`POST /api/exam/module/` (`submit_module_score`) é um endpoint antigo que
aceitava a nota enviada pelo cliente. Hoje recusa qualquer módulo e devolve
sempre 400: todos os módulos são pontuados no servidor. `POST /api/exam/writing/`
delega nele.

`POST /api/exam/score-module/` devolve a nota e o resultado de cada pergunta,
**sem as respostas certas** — o exame ainda decorre e o corpo da resposta é
visível no browser.

## Media

`exam_media.py` não exige autenticação, por uma tag `<audio>` não poder enviar o
cabeçalho `Authorization`. A protecção é a lista de extensões permitidas (os
`.txt` com as respostas vivem na mesma pasta e dão 404), a verificação do
caminho resolvido e o limite de pedidos por IP. Em produção o ficheiro é
entregue pelo nginx via `X-Accel-Redirect`.
