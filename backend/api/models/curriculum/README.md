# `api/models/curriculum/`

Estrutura do curso e palavra do dia.

- `curriculum.py` — `CurriculumLevel` (nível CEFR, com `cefr_order` a definir a
  ordem do roadmap) e `CurriculumUnit` (unidade dentro do nível, com `order`
  único por nível). `CurriculumUnit.data` guarda o que as fixtures trazem sobre
  a unidade: `steps`, `conversation`, `exercise_types`, `assessment_types`,
  `progress_check`, `variant_vocabulary` e a marca `intro_only`.
  É a chave a que se ligam lições, fichas, exercícios do Practice e do Progress
  Check, gravações e tentativas.
- `word_of_the_day.py` — `WordOfTheDayEntry`, uma entrada por
  (data, nível, variante): todos os alunos do mesmo nível e variante veem a
  mesma palavra no mesmo dia, e recarregar a página não a muda.
  `to_response_dict()` produz o corpo que o endpoint devolve.
