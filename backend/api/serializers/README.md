# `api/serializers/`

Validação e forma da entrada e da saída da API, uma pasta por domínio, a
espelhar `views/`.

`__init__.py` está vazio de propósito: cada view importa do submódulo
respectivo (`from ...serializers.account.auth import RegisterSerializer`).

| Pasta | Serializers |
|---|---|
| `account/` | Registo, verificação e mudança de password, perfil, username, eliminação de conta (`auth.py`); os três endpoints de 2FA (`two_factor.py`); relato de problemas (`support.py`). |
| `chat/` | Corpo de `POST /api/chat/` e o pedido de sugestões de resposta do free talk. |
| `curriculum/` | `CurriculumUnitSerializer` e `CurriculumLevelSerializer` do roadmap, com os campos calculados a partir de `CurriculumUnit.data` e do contexto passado pela view. |
| `exam/` | Os corpos dos endpoints do exame de nível. `session_id` é sempre o inteiro da chave primária de `ExamSession`. |
| `lesson/` | `LessonScriptTurnSerializer`: um turno de lição, com as regras por acção em `validate()`. |
| `placement/` | Abandono e resposta do teste de nivelamento. Aqui `session_id` é uma string (o UUID da sessão em cache), ao contrário do exame. `PlacementQuestionSerializer` é só representação de referência: não tem consumidor. |
| `practice/` | Correcção de respostas do banco, feedback de escrita, turnos da parte oral e da aula conduzida pelo bot. |
| `progress_check/` | Os mesmos campos do exame, nos endpoints com a mesma forma. |
| `translation/`, `tts/` | Corpo dos endpoints de tradução e de síntese de fala. |
| `user/` | Progresso e relógio de estudo, gravações de áudio, palavras guardadas. |

## Convenções

- Os erros de validação levam códigos estáveis (`password_mismatch`,
  `terms_not_accepted`, `interests_too_few`, `username_invalid_chars`), que o
  exception handler devolve em `extra.field_codes`. O frontend decide o texto a
  partir do código, nunca da mensagem.
- Ficheiros (áudio, avatar) vêm sempre em `request.FILES` e nunca por um campo
  de serializer.
- Nos endpoints de avaliação quase todos os campos são opcionais, com valor por
  omissão; é o serviço que decide o que fazer quando faltam.
