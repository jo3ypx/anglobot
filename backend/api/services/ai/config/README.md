# `api/services/ai/config/`

Prompts e parâmetros das chamadas ao modelo.

`resolve_ai_config(call)` (`llm_config.py`) devolve o prompt de sistema e os
parâmetros (temperatura, `top_p`) de cada tipo de chamada. É aqui que vive a
especificação de cada uma: escrever a mesma regra também na instrução enviada
leva o modelo a seguir ora uma ora outra.

- `free_talk_prompts.py` — persona e ortografia da variante no free talk.
- `assessment_prompts.py` — mensagens de abertura, regras e transição. O exame
  de nível e o Progress Check usam steps diferentes: o do Progress Check tem
  tom formativo e nunca menciona certificação.
- `cefr_topics.py` — temas e conteúdos por nível.
- `variant_helpers.py` — `variant_label` e `variant_spelling_instruction`.
- `exam_reference.py` — a regra de não nomear ao aluno o exame de onde o
  material foi adaptado. Partilhada pela lição, pelo free talk, pelo feedback
  de escrita e pelas justificações dos critérios.
