# `hooks/chat/practice_bank/`

A aula de exercícios de um cartão do Practice: o mesmo ecrã de chat, mas com os
exercícios e a correcção a virem do banco e não do motor das lições.

- **`usePracticeBankLesson.ts`** — a aula: pede um exercício, mostra a fala de
  abertura do bot, prende as mensagens do aluno a esse exercício através de
  `POST /api/practice/bank/lesson-turn/` e fecha-o quando ele fica feito. A aula
  tem um exercício e acaba nele, sem navegação para outro. Trata também o
  arranque pelos botões de "I'm ready" (que limpa as falas de apresentação), o
  botão de concluir, o aviso de fecho falhado com o pedido repetido, e a saída
  de volta ao cartão.
- **`useOutOfView.ts`** — diz se o cartão do exercício saiu por completo da área
  de scroll do chat e para que lado, que é o que decide o chip de voltar ao
  exercício. Sem `IntersectionObserver` devolve sempre null e o chip não
  aparece.
