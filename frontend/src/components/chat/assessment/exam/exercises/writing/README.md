# `components/chat/assessment/exam/exercises/writing/`

Os exercícios de Writing do exame de nível. Todos acabam numa caixa de escrita
com o limite de palavras e a contagem actual; o que muda entre eles é o
enunciado.

## Ficheiros

- **`WritingEssay.tsx`** — o ensaio do C2: dois textos para resumir e avaliar.
- **`EssayNotesOpinions.tsx`** — o ensaio do C1: rubrica, notas, opiniões e
  tarefa, sem textos de leitura.
- **`EssayNotes.tsx`** — o ensaio do B2: título em destaque, notas e caixa de
  escrita, sem secção de opiniões.
- **`writingConstants.ts`** — o que os três ensaios partilham: layouts de
  enunciado diferentes, a mesma chave de resposta.
- **`EmailWithNotes.tsx`** — um email anotado, com as notas do corpo mostradas
  como balões junto ao texto.
- **`WritingTaskChoice.tsx`** — escolha de tarefa: opções soltas e um grupo de
  que só se responde a uma, cada uma com o seu tipo de texto e a sua rubrica.
- **`PictureStory.tsx`** — escrever uma história a partir de uma imagem.
