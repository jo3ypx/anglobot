# `api/views/placement/`

`placement.py` — o teste de nivelamento adaptativo:

| Rota | O que faz |
|---|---|
| `POST /api/placement/start/` | Começa o teste e devolve a primeira pergunta. |
| `POST /api/placement/answer/` | Regista a resposta e devolve a pergunta seguinte, ou o resultado. |
| `POST /api/placement/time-up/` | Fecha o teste por tempo esgotado. |
| `POST /api/placement/abandon/` | Abandona o teste. |

A sessão vive em cache, identificada por um UUID, e não na base de dados: aqui
`session_id` é uma string, ao contrário do exame e do Progress Check. Só o
resultado final é persistido, em `PlacementAttempt`, e sem identificar o aluno.

A escolha da pergunta seguinte é do motor adaptativo
(`services/placement/placement_engine.py` e `irt_model.py`); o cálculo é sempre
feito no servidor.
