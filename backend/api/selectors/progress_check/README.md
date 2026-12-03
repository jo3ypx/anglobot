# `api/selectors/progress_check/`

`progress_check.py` — leitura do Progress Check e as constantes de pontuação.

## Pontuação

| Constante | O que é |
|---|---|
| `PROGRESS_CHECK_MODULE_WEIGHTS` | Peso por omissão de cada módulo: Reading & Use of English 35%, Listening 25%, Speaking 25%, Writing 15%. |
| `PROGRESS_CHECK_MODULE_WEIGHTS_OVERRIDES` | Pesos próprios de B1, C1 e C2. Listening e Speaking ficam sempre em 25%/25%; os 50% restantes dividem-se entre Reading & Use of English e Writing pela contagem real de itens desse nível. |
| `PROGRESS_CHECK_PASS_THRESHOLD` | 55%. Mais tolerante do que o exame de nível: é uma ferramenta formativa, não uma certificação. |

Os pesos são por nível, não universais: se o número de itens de uma unidade
mudar muito, o rácio deixa de ser proporcional e tem de ser revisto.

## Sessões

`progress_check_session_get`, `progress_check_recent_session_get` (período de
espera de dois dias, com `technical_failure` a não contar) e a construção das
exclusões do sorteio, com a mesma forma do exame de nível.
