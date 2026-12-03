# `api/selectors/practice/`

Leitura do Practice: que exercício mostrar a seguir, o que já está desbloqueado
e o que sugerir.

| Ficheiro | O que faz |
|---|---|
| `practice_bank.py` | `unlocked_unit_codes` (unidades com o step correspondente concluído), `practice_bank_next` / `practice_bank_next_exercise` (o exercício seguinte, preferindo os que o aluno ainda não fez), `practice_bank_list` (a lista de exercícios desbloqueados, sem conteúdo) e `content_for_learner`. |
| `suggestions.py` | `practice_suggestions` — o "Suggested for you": escolhe por skill, prefere o que está fresco e ordena os skills. |
| `topics.py` | O tópico seguinte de gramática, listening e reading. |
| `reference_sheets.py` | As fichas de referência das unidades desbloqueadas, para o painel do cartão do Practice. |

## A barreira do conteúdo

`content_for_learner` devolve uma cópia de `PracticeExercise.content` sem o
material de correcção, e não altera o original. Retira:

- no topo, `HIDDEN_CONTENT_KEYS`: `glosses`, `transcript`, `item_verbs`,
  `possible_answer`, `speakers`;
- em cada entrada de `questions`, `HIDDEN_QUESTION_KEYS`: `answer`, `accepted`,
  `clue`.

O bloco `example` fica, porque é um exemplo já resolvido que o aluno deve ver.

Qualquer caminho novo que sirva `PracticeExercise.content` ao browser tem de
passar por aqui.

## Desbloqueio

`unlocked_unit_codes` lê `UserProgress.completed_steps` e devolve as unidades em
que o step da lição correspondente ao skill está concluído
(`SKILL_TO_LESSON_STEP` faz a correspondência), opcionalmente filtradas por
nível. Sem progresso ou sem steps concluídos, devolve lista vazia.
