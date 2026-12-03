# `components/common/reference/`

As fichas de estudo e o que as acompanha. São os mesmos componentes na lição do
chat, no Practice e no modal de conteúdo de um step do roadmap.

- **`ReferenceSheetSection.tsx`** — uma secção de uma ficha: texto, dica,
  palavras (bandeira, som e sílaba tónica), exemplos, erros típicos, tabelas
  por grupos, conversas e imagens. `SheetBlocks` desenha só os blocos, para o
  texto de apoio de um exercício ou o modelo de um texto.
- **`SaveSectionButton.tsx`** — o botão de guardar uma secção da ficha, que
  alterna entre guardar e retirar sem pedir confirmação. Só aparece dentro do
  contexto das secções guardadas e para uma secção com referência.
- **`StudySheetModal.tsx`** — o material de estudo de uma competência do
  Practice: as fichas das unidades já desbloqueadas, agrupadas por nível,
  unidade e secção.
- **`TextTools.tsx`** — os botões de ler em voz alta, ler devagar e traduzir
  para um texto que não é uma mensagem do chat, como a transcrição de um
  listening ou o texto de um reading.
- **`WritingFeedbackView.tsx`** — o feedback de um texto do aluno: os tópicos
  obrigatórios, os critérios, o que melhorar, o que correu bem e a resposta
  possível.
- **`RecordingsModal.tsx`** — as gravações do aluno numa tabela, dentro de um
  modal: número, data, duração, ouvir, analisar a pronúncia e apagar.
