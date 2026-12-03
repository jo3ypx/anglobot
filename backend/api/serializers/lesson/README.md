# `api/serializers/lesson/`

`lesson_script.py` — `LessonScriptTurnSerializer`, o corpo de
`POST /api/lesson/script/`.

Identifica o step (`unit_id`, `step`, `variant`) e a acção pedida ao motor
(`action`, das aceites em `services/lesson/script/service.py:ACTIONS`), e traz
os dados de que essa acção precisa: `block_id`, `text`, `answers`, `attempt`,
`phase`, `transcript`, `history`, `transcripts`, `stage` e `ui_language`.

`validate()` aplica as regras que dependem da acção:

- `block_id` é obrigatório fora de `begin`, `start` e `message`;
- `text` é obrigatório em `answer`, `message` e `writing`;
- as chaves de `answers` e de `transcripts` têm de ser números, com o máximo de
  100 respostas;
- cada turno de `history` tem exactamente `role` (`user` ou `assistant`) e
  `content`.
