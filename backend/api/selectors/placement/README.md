# `api/selectors/placement/`

`placement.py` — leitura do banco do teste de nivelamento:
`placement_questions_active_list()` e `placement_question_get(question_id=)`.

A escolha da pergunta seguinte não é feita aqui: é do motor adaptativo
(`services/placement/placement_engine.py` e `irt_model.py`). A sessão em curso
vive em cache, não na base de dados.
