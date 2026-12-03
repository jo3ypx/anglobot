# `api/serializers/curriculum/`

`roadmap.py` — a forma do roadmap enviada ao frontend.

- `CurriculumUnitSerializer` expõe `code` como `id` (é o que o frontend usa nas
  rotas e compara com `UserProgress.current_unit_code`) e calcula os campos a
  partir de `CurriculumUnit.data`: `steps`, `conversation`, `exercise_types`,
  `assessment_types`, `progress_check`, `variant_vocabulary`.
- `lock_status` vem do contexto (`context["lock_statuses"]`), montado pela view.
  **Uma unidade que não conste do contexto fica `locked`**, nunca aberta.
- `under_construction` e `intro_only` vêm dos selectors do currículo;
  `under_construction` aceita `context["progress_check_units"]` para não fazer
  uma consulta por unidade.
- `CurriculumLevelSerializer` expõe `code` como `cefr` e `title` como `label`,
  aninha as unidades activas por ordem e calcula `has_exam` a partir de
  `context["exam_levels"]`.
