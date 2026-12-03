# `api/models/lesson/`

Conteúdo e estado das lições.

- `lesson_content.py` — `LessonStepContent`: o guião de um step, um registo por
  (unidade, variante, step), importado por `load_lessons` de
  `fixtures/dashboard/roadmap/lesson/<NÍVEL>/<variante>/unit_<N>/<step>.json`.
  Só são aceites guiões com `"engine": 2`. `step` é texto livre, porque níveis
  diferentes podem ter steps diferentes.
- `lesson_session.py` — `LessonStepSession`: o estado de um aluno num step
  (bloco actual, conversa já produzida, pontuações, factos que o aluno deu), um
  registo por (aluno, unidade, variante, step). A forma de `state` está em
  `services/lesson/script/engine.py:new_state`, o único sítio que a altera. É o
  que permite retomar o step depois de um refresh.
- `reference_sheet.py` — `ReferenceSheet`: a ficha de conteúdo de uma unidade
  para uma skill, um registo por (unidade, variante, skill). Fonte única: os
  cartões de ensino das lições são secções destas fichas, e o painel de
  referência do Practice mostra a ficha inteira. A forma de `content` está em
  `services/lesson/script/sheets.py`.
