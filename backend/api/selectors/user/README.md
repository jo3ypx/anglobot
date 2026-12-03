# `api/selectors/user/`

Leitura do percurso e do conteúdo pessoal do aluno.

| Ficheiro | Funções |
|---|---|
| `progress.py` | `progress_get`, `completed_lessons_get`, `completed_steps_by_unit_get`, `average_accuracy_get`, `total_words_get`, `time_to_level_up_get`, `milestones_get`, `effective_streak`. |
| `vocabulary.py` | `vocabulary_list`, `vocabulary_entry_dict` — as palavras guardadas e a forma de cada uma. |
| `audio_recordings.py` | `recordings_list` — as gravações, filtradas por unidade, variante, step e exercício. |
| `interests.py` | `interests_active_list` — os interesses activos, para o onboarding e o perfil. |

Notas:

- `effective_streak` devolve a sequência **já ajustada ao fuso do aluno**: uma
  sequência sem actividade ontem nem hoje conta zero, mesmo que o campo
  `current_streak` ainda tenha o valor antigo.
- `total_words_get` conta as palavras, sem repetidas, das fichas de vocabulário
  das unidades cujo step de vocabulário está concluído nessa variante. As
  palavras guardadas na Word of the Day não entram nesta contagem.
- `completed_steps_by_unit_get` é o detalhe por step dentro de cada unidade;
  `completed_lessons_get` é a lista de unidades concluídas com data.
