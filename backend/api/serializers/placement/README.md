# `api/serializers/placement/`

`placement.py` — o teste de nivelamento.

- `AbandonPlacementSerializer` e `SubmitPlacementAnswerSerializer`: aqui
  `session_id` é **uma string** — o UUID da sessão guardada em cache
  (`services/placement/placement_session.py`) — ao contrário do exame e do
  Progress Check, onde é o inteiro de uma sessão em base de dados.
  `question_id` é a chave primária de `PlacementQuestion`.
- `PlacementQuestionSerializer` não tem consumidor: o que é enviado ao frontend
  é montado por `services/placement/placement_engine.py:serialise_question`.
  Fica como representação de referência do modelo.
