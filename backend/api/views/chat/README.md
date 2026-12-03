# `api/views/chat/`

`chat.py` — os endpoints de conversa:

| Rota | O que faz |
|---|---|
| `POST /api/chat/` | Resposta do bot a uma mensagem do aluno (`ChatView`). Regista também o dia na sequência de dias. |
| `POST /api/chat/transcribe/` | Transcreve o áudio da caixa de mensagem; o ficheiro vem em `request.FILES`. Não aceita sessão nenhuma, ao contrário da transcrição do exame. |
| `POST /api/chat/free-talk/suggested-replies/` | Sugestões de resposta para o aluno. |
| `GET /api/chat/free-talk/topics/` | Temas de conversa, a partir dos interesses do aluno. |
| `GET /api/chat/block-status/` | Se as conversas da conta estão bloqueadas, e até quando. Lido antes de se entrar numa conversa, para os cartões barrarem a entrada. |

As lições não passam por aqui: o turno de uma lição é
`POST /api/lesson/script/`, conduzido por `services/lesson/script/`, e tem
contador de pedidos próprio (scope `lesson`). O bloqueio das conversas, esse,
vale nas duas bandas e na aula do Practice (`services/moderation/strikes.py`).

O tempo de estudo também não vem daqui — vem do relógio de estudo
(`POST /api/progress/study-ping/`).
