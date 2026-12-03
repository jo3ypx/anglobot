# `components/chat/assessment/placement/`

O teste de nivelamento do onboarding. É adaptativo e tem uma pergunta de cada
vez; o estado vive em `hooks/chat/placement/`.

## Ficheiros

- **`PlacementQuestionCard.tsx`** — a pergunta actual, no mesmo bloco dos
  exercícios das outras avaliações: instrução única, enunciado e botões de opção
  ou caixa de texto. O enunciado pode ter lacunas.
- **`PlacementResultModal.tsx`** — o resultado: nível CEFR estimado e o botão
  que guarda o onboarding e segue para o roadmap. Se a gravação falhar, o botão
  passa a *Tentar de novo*.
