# `api/models/progress_check/`

Progress Check — o teste de fim de unidade.

- `progress_check_exam.py` — `ProgressCheckExercise` (banco, uma linha por
  unidade/variante/módulo/exercício/opção), `ProgressCheckExamManager.generate()`
  (mesmo sorteio do exame de nível) e `ProgressCheckExam` (o conjunto sorteado).
- `session.py` — `ProgressCheckSession`: nota e feedback por módulo, nota final
  ponderada, estado e o material de retoma.

Estrutura paralela à de `models/exam/`, mas em tabelas próprias e sem código
partilhado: aqui o exercício pertence a uma `CurriculumUnit` e não a um nível.
Na mesma tabela, as chaves naturais dos dois bancos colidiriam.

Duas diferenças face ao exame de nível:

- Reading e Use of English são **um só** módulo, com uma nota só.
- `demo = True` marca as sessões abertas fora de ordem pelo flag
  `progress_check_unlocked`: não contam para o percurso e o histórico
  identifica-as como demonstração.

Os pesos de cada módulo e o limiar de aprovação vivem em
`selectors/progress_check/progress_check.py`
(`PROGRESS_CHECK_MODULE_WEIGHTS`, os ajustes por nível em
`PROGRESS_CHECK_MODULE_WEIGHTS_OVERRIDES` e `PROGRESS_CHECK_PASS_THRESHOLD`).
