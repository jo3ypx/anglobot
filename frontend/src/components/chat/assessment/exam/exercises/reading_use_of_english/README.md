# `components/chat/assessment/exam/exercises/reading_use_of_english/`

Os exercícios de Reading & Use of English do exame de nível, um componente por
`exercise_type`. As lacunas, o marcador da palavra-chave e o layout de
referência vêm de `shared/ui/`.

## Ficheiros

- **`GappedText.tsx`** — a peça comum: um texto com lacunas `[[N]]`
  transformadas em campos de resposta, usada pelo cloze, pelo open cloze e pela
  formação de palavras. Aceita imagens e textos em formato de email.
- **`MultipleChoiceCloze.tsx`** — texto com lacunas e as opções de cada lacuna,
  escolhidas num selector dentro da própria lacuna.
- **`OpenCloze.tsx`** — texto com lacunas de resposta livre.
- **`WordFormation.tsx`** — texto com lacunas e a palavra de base de cada uma.
- **`KeyWordTransformation.tsx`** — frase original, palavra-chave e
  frase-modelo com a lacuna embutida.
- **`GrammarMultipleChoice.tsx`** — frases soltas, cada uma com uma lacuna e
  três opções.
- **`MultipleChoiceReading.tsx`** — um texto e perguntas de escolha múltipla. O
  texto pode ter uma imagem inicial e marcadores de linha.
- **`ReadingShortTexts.tsx`** — textos curtos (avisos, mensagens, emails), cada
  um com uma pergunta de escolha múltipla.
- **`ReadingShortTextSource.tsx`** — o texto curto em si, com o aspecto do seu
  tipo de fonte.
- **`ReadingGappedTextOptions.tsx`** — texto lacunado em que cada lacuna recebe
  uma frase da lista de opções, que fica ao lado do texto.
- **`ReadingMultipleMatching.tsx`** — pessoas ou tópicos com fotografia e
  descrição, e perguntas a associar a cada um.
- **`ReadingMultipleMatchingOptions.tsx`** — o mesmo, mas com as opções só em
  texto e em maior número do que os itens, ao lado em vez de no fim da página.
