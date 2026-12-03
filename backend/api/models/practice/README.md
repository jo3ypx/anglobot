# `api/models/practice/`

`PracticeExercise` (`practice_exercise.py`) — o banco de exercícios do Practice, transcritos de manuais e
nunca gerados pelo modelo de linguagem. Um registo por ficheiro de origem
(`fixture_key`), ligado a uma `CurriculumUnit`, a uma variante e a um `skill`.

`EXERCISE_TYPE_CHOICES` é a referência da forma de `content` de cada tipo de
exercício: cada entrada tem, em comentário, a estrutura exacta que o parser de
`management/commands/load_practice_exercises.py` produz e que o componente do
frontend desenha.

`content` guarda também o material de correcção (respostas, pistas, definições,
explicações das opções erradas). Quem servir este campo ao browser tem de
retirar essas chaves primeiro — é o que `selectors/practice/practice_bank.py`
faz. `source` não é preenchido pela importação e nunca é servido.
