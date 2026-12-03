# `components/chat/assessment/utils/`

Funções de apresentação partilhadas pelas avaliações e pelo banco do Practice.

## Ficheiros

- **`markdown.tsx`** — `renderBold`: converte o negrito e o itálico em sintaxe
  markdown dos textos vindos do backend em elementos React. O exame e o
  Progress Check usam-no nas instruções, nas rubricas e nos títulos; o banco do
  Practice usa-o em todo o texto que o aluno lê.
