# `api/serializers/chat/`

`chat.py` — os dois corpos dos endpoints de conversa:

- `ChatRequestSerializer` (`POST /api/chat/`): `message` (obrigatória),
  `history`, `mode`, `step_id`, `lesson_context` e `variant`, que define a
  persona do bot.
- `FreeTalkSuggestedRepliesSerializer`: `history` e `topic`, para as sugestões
  de resposta quando o free talk parte de conteúdo guardado.

As lições não passam por aqui: o turno de uma lição é
`serializers/lesson/lesson_script.py`, tratado pelo motor em
`services/lesson/script/`.
