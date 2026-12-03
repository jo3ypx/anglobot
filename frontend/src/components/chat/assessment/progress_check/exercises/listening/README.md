# `components/chat/assessment/progress_check/exercises/listening/`

Os exercícios de Listening do Progress Check. As reproduções do áudio são
contadas por ficheiro, fora do componente (no `useProgressCheckFlow`), para não
voltarem a zero quando o aluno sai do exercício e volta.

## Ficheiros

- **`MultipleChoiceLong.tsx`** — um único áudio para várias perguntas de escolha
  múltipla.
- **`MultipleChoiceShortExtracts.tsx`** — extractos curtos, cada item com o seu
  áudio, contexto, pergunta e opções.
- **`ChecklistAndWordChoice.tsx`** — duas partes sobre o mesmo áudio: uma lista
  a assinalar e a escolha da palavra certa em cada frase.
- **`SentenceCompletion.tsx`** — frases para completar, com a lacuna mostrada
  como campo embutido.
