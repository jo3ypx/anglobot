# `api/models/chat/`

`moderation.py` — `FreeTalkModeration`, o estado de moderação das conversas de um
aluno, uma linha por conta (`OneToOneField`, `CASCADE`). O nome é do tempo em que
a moderação só cobria o free talk; hoje o âmbito é a conta inteira.

| Campo | O que guarda |
|---|---|
| `warnings` | Momentos (ISO 8601, UTC) dos avisos ainda válidos, das últimas 24 horas, ganhos em qualquer conversa da conta |
| `meaning_asked_at` | Quando o aluno perguntou o significado de um palavrão pela primeira vez; essa não conta como aviso |
| `blocked_until` | Até quando as conversas da conta estão bloqueadas — roadmap, Practice e free talk; `NULL` sem bloqueio |

Escrito por `services/moderation/strikes.py`. Fica no servidor para um refresh
ou uma conversa nova não contornarem o bloqueio.

As conversas em si não são guardadas neste modelo: a conversa de uma lição vive
em `LessonStepSession.state` e o free talk só existe no browser.
