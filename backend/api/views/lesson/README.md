# `api/views/lesson/`

| Rota | Ficheiro | O que faz |
|---|---|---|
| `POST /api/lesson/script/` | `script.py` | Um turno de um step com guião: começar ou retomar, continuar, corrigir, responder, perguntar, entregar texto e os turnos da parte oral. A lógica está em `services/lesson/script/`. |
| `GET /api/lesson/step-content/` | `step_content.py` | O conteúdo de um step **já concluído**, para o modal de material de estudo. Um step por concluir dá 404. |

O turno tem contador de pedidos próprio (scope `lesson`, 60 por minuto),
separado do `chat` do free talk. Conta para o tempo de estudo e para a sequência
de dias, e aceita `ui_language`, a língua dos comentários do feedback do texto
escrito.
