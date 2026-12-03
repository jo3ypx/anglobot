# `components/chat/assessment/exam/exercises/listening/`

Os exercícios de Listening do exame de nível, um componente por
`exercise_type`. O leitor de áudio, o limite de reproduções e o cabeçalho vêm
de `shared/ui/`; o formato de cada ficheiro de conteúdo está no
`load_exam_exercises.py` do backend.

## Ficheiros

- **`MultipleChoiceLong.tsx`** — um áudio longo e perguntas de escolha múltipla.
- **`MultipleChoiceExtracts.tsx`** — até três excertos curtos, cada um com o seu
  áudio e as suas perguntas.
- **`MultipleChoiceShortExtracts.tsx`** — extractos curtos em que cada item tem
  o seu contexto, o seu áudio e uma pergunta.
- **`MultipleChoiceContextItems.tsx`** — itens independentes, cada um com o seu
  contexto, a sua pergunta e o seu áudio, sem áudio partilhado.
- **`MultipleMatching.tsx`** — correspondência: para cada tarefa, cada orador
  escolhe uma das opções.
- **`MultipleMatchingSimple.tsx`** — cada pergunta é respondida por uma pessoa
  de uma lista partilhada, podendo a mesma pessoa servir várias perguntas.
- **`SimpleMatching.tsx`** — associar cada item a uma opção de uma lista, com ou
  sem repetição de opções.
- **`MultipleSelect.tsx`** — cada pergunta tem várias respostas certas. A
  resposta fica guardada como letras separadas por vírgulas.
- **`PictureMultipleChoice.tsx`** — perguntas cujas opções são imagens.
- **`SentenceCompletion.tsx`** — frases para completar; uma lacuna na frase vira
  campo embutido, e sem lacuna o campo fica por baixo.
- **`NoteCompletion.tsx`** — notas para completar, com segmentos de texto dado e
  lacunas numeradas.
- **`ListeningGapFill.tsx`** — título e contexto opcionais, o leitor de áudio e
  um campo de texto por frase.
