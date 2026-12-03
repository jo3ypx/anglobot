# `api/serializers/progress_check/`

`progress_check.py` — os corpos dos endpoints do Progress Check: início ou
retoma, abandono, gravação de respostas parciais, transcrição de uma resposta
oral, correcção de um módulo e conclusão.

São os mesmos campos de `serializers/exam/assessment.py` nos endpoints com a
mesma forma, com duas diferenças: aqui a sessão é identificada pela unidade
(`unit_code`) em vez do nível, e `session_id` é a chave primária de
`ProgressCheckSession`.
