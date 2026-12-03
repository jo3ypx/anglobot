# `components/chat/assessment/progress_check/`

O Progress Check de uma unidade: o que desenha cada exercício e o resultado. O
estado, os tempos e a submissão vivem em `hooks/chat/progress_check/`.

## Ficheiros

- **`ProgressCheckExercise.tsx`** — um exercício: caixa, número, enunciado e o
  componente do tipo. A pontuação não passa por aqui — o módulo é submetido pelo
  `advanceModule` do fluxo.
- **`pickProgressCheckExerciseComponent.tsx`** — escolhe esse componente a
  partir do `exercise_type`. É separado do do exame porque os tipos do Progress
  Check não são os mesmos. Um tipo sem componente mostra um aviso.
- **`exerciseProps.ts`** — as props dos componentes de exercício. Os de Speaking
  são a excepção: recebem o `content` já tratado, e não o exercício inteiro.

## Pastas

- **`exercises/`** — os componentes de cada tipo de exercício, por módulo:
  `listening/`, `reading_use_of_english/`, `speaking/` e `writing/`.
- **`results/`** — o modal do resultado.
