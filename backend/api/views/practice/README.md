# `api/views/practice/`

| Ficheiro | Rotas |
|---|---|
| `practice_bank.py` | `GET /api/practice/bank/{next,list}/`, `POST /api/practice/bank/{answer,lesson-turn}/`, `GET /api/practice/suggestions/`, `POST /api/practice/writing/feedback/`, `POST /api/practice/speaking/{turn,finish}/`. |
| `reference_sheets.py` | `GET /api/practice/reference-sheets/`. |
| `saved_sections.py` | `GET`/`POST /api/practice/saved-sections/`, `DELETE /api/practice/saved-sections/<id>/`. |
| `topics.py` | `GET /api/practice/{grammar,listening,reading}/next/`. |

O exercício devolvido nunca leva o material de correcção: passa sempre por
`selectors/practice/practice_bank.py:content_for_learner`.

`attempt` (`first` ou `retry`) e `stage` (`first` ou `rewrite`) decidem se a
tentativa é registada: só a primeira cria um `LearningAttempt`.

Guardar uma secção já guardada devolve 200 em vez de 201.
