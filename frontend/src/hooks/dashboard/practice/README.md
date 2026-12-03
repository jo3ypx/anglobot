# `hooks/dashboard/practice/`

Os dados e o estado das páginas do Practice.

- **`useLearnerSettings.ts`** — a variante activa e o nível CEFR da conta, com
  uma marca que diz quando os pedidos de dados já podem sair. Acompanha as
  trocas de variante feitas na barra lateral.
- **`useSavedSections.ts`** — as secções de fichas que o aluno guardou numa
  variante: uma leitura por página, e guardar e retirar com o estado a mudar
  antes da resposta e a voltar atrás se o pedido falhar.
- **`savedSectionsContext.ts`** — o contexto que leva esse estado ao botão de
  guardar. Sem provider, o botão não aparece.
- **`usePracticePageExit.ts`** — a saída de uma página do Practice: mostra o
  modal de saída e só depois muda de página.
