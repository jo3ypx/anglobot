# `components/chat/assessment/shared/exercises/`

Os exercícios que o exame e o Progress Check desenham exactamente da mesma
maneira. Um exercício só está aqui quando os dois o mostram igual; o que muda
entre avaliações fica na pasta de cada uma.

## Ficheiros

- **`EmailWindow.tsx`** — a janela de email dos exercícios que mostram um email
  de origem: o Writing das duas avaliações e o reading do banco do Practice.
  `from` e `to` são opcionais; o corpo aceita `**negrito**` e respeita as
  quebras de linha.
- **`GuidedEmail.tsx`** — Writing com resposta em email: o email ou anúncio de
  origem quando existe, a tarefa com as notas de apoio, e a caixa de resposta
  com o limite de palavras e a contagem actual.
