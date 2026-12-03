# `pages/dashboard/practice/`

As páginas da secção Practice: o hub com os dez cartões, a página de cada
skill, as sugestões, os guardados e a palavra do dia.

## Ficheiros

- **`Practice.tsx`** — o hub com os dez cartões: *Suggested for You*, *Chat
  Freely*, *Word of the Day*, *Guardados* e os seis skills. O *Chat Freely*
  abre o free talk na própria página.
- **`PracticeSkill.tsx`** — a página de um skill (Vocabulário, Gramática,
  Leitura, Compreensão oral, Fala, Escrita), nas seis rotas
  `/dashboard/practice/<skill>`: os exercícios do banco já desbloqueados nesse
  skill (`GET /api/practice/bank/list/`), numa gaveta por nível (uma aberta de
  cada vez) e, dentro dela, por unidade e por formato de exercício; "Começar a
  praticar" abre a aula de exercícios; o X volta ao Practice. Na Fala mostra
  também as conversas livres dos cenários das unidades feitas
  (`GET /api/speaking/bank/`). Só entra conteúdo do banco: o das lições revê-se
  no roadmap, no modal "Conteúdo da lição". O material de estudo é
  a excepção, porque a ficha de uma unidade é a mesma nos dois sítios.
- **`Suggestions.tsx`** — *Suggested for You*: até cinco exercícios sugeridos
  com o motivo (`GET /api/practice/suggestions/`), um lugar por skill, numa
  lista com o desenho das páginas de skill. Sem sugestões, abre uma conversa
  livre sobre o tema do próximo exercício do banco.
- **`Saved.tsx`** — o cartão *Guardados*: as palavras guardadas, numa grelha de
  cartões, e as secções de ficha guardadas, numa gaveta por nível com as
  unidades lá dentro, como nas páginas de skill. Filtros por skill com a
  contagem de cada um; `?filter=` abre num deles, que é por onde os atalhos
  das outras páginas entram.
- **`WordOfTheDay.tsx`** — a palavra do dia, com o botão para a guardar e para
  conversar sobre ela no free talk, e o atalho para as palavras guardadas no
  cabeçalho.
