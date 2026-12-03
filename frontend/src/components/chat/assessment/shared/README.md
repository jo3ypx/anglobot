# `components/chat/assessment/shared/`

O que o exame de nível e o Progress Check têm igual. Os dois desenham
exercícios, contam tempo, limitam reproduções de áudio e avisam antes de
submeter; tudo o que é comum aos dois vive aqui, e cada um junta o que tem de
próprio na sua pasta (`exam/` e `progress_check/`).

## Ficheiros

- **`exerciseProps.ts`** — as partes das props de um exercício que os dois têm
  iguais. Cada avaliação junta-as ao seu tipo próprio no seu `exerciseProps.ts`,
  que é o que os componentes importam.

## Pastas

- **`exercises/`** — os exercícios desenhados exactamente da mesma maneira nas
  duas avaliações.
- **`modals/`** — os modais partilhados: abandono, áudio a tocar, cálculo do
  resultado, submissão de módulo e tempo esgotado.
- **`ui/`** — as peças de interface partilhadas: leitor de áudio, temporizador,
  lacunas, botões de opção, navegação entre exercícios e campo de resposta
  falada.
