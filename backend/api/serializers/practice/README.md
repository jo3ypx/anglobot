# `api/serializers/practice/`

`practice_bank.py` — os corpos dos endpoints do Practice.

| Serializer | O que valida |
|---|---|
| `PracticeBankNextQuerySerializer` | Skill, variante, nível e, opcionalmente, um `exercise_id` concreto (vindo das sugestões). |
| `PracticeSuggestionsQuerySerializer` | Variante e nível das sugestões. |
| `PracticeBankAnswerSerializer` | As respostas por número de pergunta e se é a 1.ª correcção (`first`) ou uma repetição (`retry`). |
| `PracticeWritingFeedbackSerializer` | O texto escrito, com `stage` (`first` ou `rewrite`) e a língua dos comentários. |
| `PracticeSpokenTurnSerializer` | Um turno da parte oral: fase e transcrição. |
| `PracticeSpokenFinishSerializer` | O fecho: transcrição por fase, gravações e, no long turn, a duração. |
| `PracticeBankLessonTurnSerializer` | Um turno da aula conduzida pelo bot à volta de um exercício. |

Validações próprias:

- as chaves de `answers` e de `transcripts` têm de ser números (máximo de 100
  respostas e de 20 fases);
- `score` só aceita `{"correct", "total"}`, com `correct` não superior a `total`;
- na fase `message` da aula, a mensagem não pode ser vazia.

`attempt` e `stage` distinguem a tentativa registada da repetição: só a primeira
cria um `LearningAttempt`.
