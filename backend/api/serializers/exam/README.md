# `api/serializers/exam/`

`assessment.py` — os corpos dos endpoints do exame de nível.

`session_id` é sempre o inteiro da chave primária de `ExamSession`, em todos os
serializers deste ficheiro (no teste de nivelamento é uma string, porque lá a
sessão vive em cache).

| Serializer | Endpoint |
|---|---|
| `StartExamSerializer` | Início ou retoma de um módulo. |
| `ScoreModuleSerializer` | Correcção de um módulo no servidor. |
| `SubmitModuleScoreSerializer` | `submit_module_score` e `submit_writing`. |
| `SubmitSpeakingSerializer` | Entrega do Speaking. |
| `TranscribeSpeakingAnswerSerializer` | Transcrição de uma resposta oral. |
| `SpeakingDialogueTurnSerializer` | Um turno do diálogo de Speaking. |
| `ExamSpeakingLongTurnSerializer` | Long turn; **`session_id` obrigatório**. |
| `SaveAnswersSerializer` | Respostas parciais e posição actual. |
| `AbandonExamSerializer` | Abandono, com o motivo. |
| `CompleteExamSerializer` | Conclusão da sessão. |

Quase todos os campos são opcionais, com valor por omissão: é o serviço que
decide o que fazer quando faltam. Ficheiros de áudio vêm em `request.FILES`,
nunca por um campo destes.
