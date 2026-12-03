# `components/chat/assessment/exam/exercises/speaking/`

Os exercícios de Speaking do exame de nível. A resposta é sempre falada
(`SpeechToTextField`, em `shared/ui/`) e cada parte tem o temporizador com os
tempos do guião oficial.

## Ficheiros

- **`Interview.tsx`** — Exercise 1, a entrevista: perguntas uma de cada vez.
- **`LongTurn.tsx`** — Exercise 2: descrever e comparar fotografias. As duas
  fotografias e as duas perguntas são escolhidas uma única vez por sessão e
  guardadas no servidor, por isso um refresh não as muda.
- **`PictureDiscussion.tsx`** — Exercise 2 do A1 e do A2: uma imagem partilhada,
  com perguntas de opinião, sobre cada actividade e de preferência.
- **`PictureDiscussionDescription.tsx`** — descrever pessoas a partir de
  fotografias separadas. Imagens que não carregam são substituídas por um aviso.
- **`CollaborativeTask.tsx`** — Exercise 3: um cartão de discussão com diálogo
  dinâmico (o aluno fala, o bot comenta e pergunta), seguido da discussão final
  com perguntas fixas.
- **`IllustratedCollaborativeTask.tsx`** — o mesmo no B1, com a situação e a
  imagem das opções tal como estão na página do livro.
- **`speakingTypes.ts`** — os tipos e os limites do diálogo do Exercise 3,
  partilhados pelos dois componentes acima.
