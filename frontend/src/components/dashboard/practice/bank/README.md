# `components/dashboard/practice/bank/`

Os exercícios do banco do Practice. São usados na aula de exercícios do cartão
(`ChatInterface` com `purpose` `"practice-bank"`) e reproduzem o formato do
livro: a mesma tabela, a mesma caixa de palavras, o mesmo balão de fala.

Nenhum destes exercícios é dos que aparecem nas lições: o banco e o roadmap não
partilham conteúdo.

## Ficheiros

### A moldura

- **`PracticeExerciseBlock.tsx`** — um exercício inteiro: enunciado, material de
  apoio, perguntas do tipo, correcção e acções.
- **`itemProps.ts`** — as props dos componentes que desenham as perguntas. São
  sempre as mesmas, porque quem as passa é sempre o `PracticeExerciseBlock`.
- **`ItemFeedback.tsx`** — a correcção de uma pergunta: certa ou errada, a pista
  e a explicação da opção escolhida, e a resposta certa só quando o backend a
  envia.
- **`renderGapStem.tsx`** — a frase com lacunas, com o texto escolhido em cada
  uma (ou um espaço em branco).

### Responder

- **`ChoiceItems.tsx`** — as perguntas de escolha: frase com lacuna, enunciado
  solto, ou diálogo curto com uma lacuna, falante a falante como no livro.
- **`MatchingGrid.tsx`** — correspondência em que as opções aparecem uma vez e
  cada item tem só os botões das letras, como o *match 1–3 with a–c* do livro.
- **`StatementTable.tsx`** — frases soltas com a mesma escolha para todas, numa
  tabela com uma linha por frase e uma coluna por opção.
- **`ExcerptOrderItem.tsx`** — pôr excertos ou falas por ordem, com botões
  numerados em vez de arrastar.
- **`TypedItems.tsx`** — os exercícios de resposta construída, todos por toque:
  tocar na lacuna e depois na palavra da caixa.
- **`WordBox.tsx`** — a caixa de palavras desses exercícios, presa ao topo da
  área de scroll enquanto o exercício está à vista.
- **`WrittenGapItems.tsx`** — os exercícios em que o aluno escreve na lacuna,
  com as peças do exame (lacuna embutida e marcador da palavra-chave).
- **`GuidedWritingItem.tsx`** — o writing guiado: texto de apoio ao lado, tarefa
  com os tópicos ou com a ficha que dá os dados, caixa de escrita e feedback
  formativo.
- **`SpokenRoleplayItem.tsx`** — a parte oral de uma secção de speaking: a
  situação, os papéis, as expressões a usar e a conversa por fases.
- **`SpokenLongTurnItem.tsx`** — o long turn falado, no formato do exame de
  Proficiency: o cartão com a pergunta e as ideias, o long turn do aluno e a
  discussão com o bot.

### Material de apoio

- **`PracticeAudioPlayer.tsx`** — o leitor do áudio de um listening. Antes da
  correcção final o número de reproduções está limitado; depois, o aluno ouve as
  vezes que quiser. O botão 0,75× abranda o áudio.
- **`DialogueReference.tsx`** — os diálogos do livro de onde vêm as opções de um
  matching, cada um no seu cartão.
- **`LetterCard.tsx`** — a carta em papel, sem a janela de email. No reading
  mostra o número de cada parágrafo, como no livro; no writing, não.
- **`ForumPost.tsx`** — o post de fórum como está no livro, com a barra e os
  contadores em texto, que não fazem nada.
- **`FactFile.tsx`** — a ficha pessoal e o perfil do livro, com a faixa do
  título e uma linha por campo.
- **`SpeechBubble.tsx`** — o balão de fala de um item, por cima da frase com a
  lacuna e com a ponta virada para ela.
