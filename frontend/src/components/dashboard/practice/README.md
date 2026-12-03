# `components/dashboard/practice/`

As peças das páginas do Practice. Cada cartão do hub abre uma página própria
(`pages/dashboard/practice/`), e o que essas páginas têm em comum está aqui.

## Ficheiros

- **`PracticePageModals.tsx`** — a entrada e a saída das páginas do Practice,
  igual em todas: um modal de carregamento enquanto a página abre e outro
  enquanto sai, com o nome do cartão no texto. Anda a par do hook
  `usePracticePageExit`.
- **`SavedShortcut.tsx`** — o atalho para o cartão *Guardados* no cabeçalho de
  uma página do Practice, com a contagem e já com o filtro dessa página
  escolhido (`?filter=`). Não se desenha sem nada guardado.
- **`PracticeLevelGroup.tsx`** — as peças com que as listas do Practice se
  organizam: o nome de uma unidade ("Unidade 2 — Going to extremes", como no
  roadmap) e a gaveta de um nível, que abre e fecha e diz quantos exercícios
  tem e quantos estão feitos.

## Pastas

- **`bank/`** — os exercícios do banco do Practice: um componente por formato,
  mais a correcção e o material de apoio.
- **`word/`** — a palavra do dia e as palavras guardadas.
