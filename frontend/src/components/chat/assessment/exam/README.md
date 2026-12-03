# `components/chat/assessment/exam/`

O exame de nível: o que desenha cada exercício e o resultado final. O estado da
sessão, os tempos e a submissão vivem em `hooks/chat/exam/`.

## Ficheiros

- **`ExamExercise.tsx`** — um exercício: número, enunciado e o componente do
  tipo de exercício.
- **`pickExamExerciseComponent.tsx`** — escolhe esse componente a partir do
  `exercise_type`. Um tipo sem componente mostra um aviso.
- **`exerciseProps.ts`** — as props que os componentes de exercício recebem. São
  sempre as mesmas, porque quem as passa é sempre o `pickExamExerciseComponent`.

## Pastas

- **`exercises/`** — os componentes de cada tipo de exercício, por módulo:
  `listening/`, `reading_use_of_english/`, `speaking/` e `writing/`.
- **`results/`** — o modal do resultado final.
