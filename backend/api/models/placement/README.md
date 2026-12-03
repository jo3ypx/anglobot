# `api/models/placement/`

Teste de nivelamento adaptativo. Os dois modelos vivem em `placement.py`.

- `PlacementQuestion` — banco de perguntas, com os parâmetros do modelo IRT de
  três parâmetros: `difficulty` (b), `discrimination` (a) e `guessing` (c),
  usados por `services/placement/irt_model.py` para estimar a capacidade do
  aluno e escolher a pergunta seguinte. `anchor_item` e `overlap_band` ligam
  níveis contíguos; `content_group` evita repetir o mesmo ponto; `source_pk`
  identifica a pergunta no ficheiro de origem, entre importações.
- `PlacementAttempt` — registo agregado de um teste concluído: nível atribuído,
  capacidade estimada (θ), erro-padrão (SEM), intervalo de confiança e
  contagens.

`PlacementAttempt` **não tem campo de utilizador**. É lido apenas por
`selectors/analytics.py:placement_stats_get`, para estatísticas da população; o
histórico por aluno não é guardado. Por isso o teste de nivelamento também não
entra na exportação de dados pessoais.

A sessão em curso do teste não é um modelo: vive em cache, identificada por um
UUID (`services/placement/placement_session.py`).
