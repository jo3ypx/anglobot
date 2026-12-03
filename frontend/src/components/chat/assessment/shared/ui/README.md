# `components/chat/assessment/shared/ui/`

As peças de interface dos exercícios, partilhadas pelo exame de nível, pelo
Progress Check e, algumas, pelo teste de nivelamento e pelo banco do Practice.

## Ficheiros

### A moldura de um exercício

- **`ExerciseWithProgress.tsx`** — a área do exercício actual: cabeçalho
  "Exercise N of M" (ou "Question N") e o exercício por baixo. Ao mudar de
  exercício, a área de scroll volta ao início e o foco passa para o cabeçalho.
- **`ExerciseProgressHeader.tsx`** — o cabeçalho em si: o rótulo com o número e
  uma barra por exercício (concluído, actual ou por fazer).
- **`ExerciseNavigationBar.tsx`** — o rodapé: botão para o exercício anterior, a
  partir do segundo, e à direita o seguinte ou, no último, terminar o módulo.
- **`StickyExerciseBar.tsx`** — barra presa à área de scroll enquanto o
  exercício está à vista, para guardar o que o aluno tem de usar ao responder.
- **`ReferenceSplit.tsx`** — o layout de um exercício respondido a partir de um
  material de referência: a partir de 1024 px, referência e respostas lado a
  lado, com scroll próprio na coluna da referência.

### Responder

- **`OptionButton.tsx`** — botão de opção (letra e texto) das escolhas
  múltiplas, com `aria-pressed` e o texto em `lang="en"`.
- **`GapSelect.tsx`** — selector de resposta dentro da própria lacuna, com a
  frase à volta à vista. É um `<select>` nativo, para o teclado e os leitores de
  ecrã funcionarem sem código extra.
- **`InlineGapInput.tsx`** — a lacuna escrita embutida numa frase ou num texto.
- **`TextAnswerInput.tsx`** — campo de texto de uma linha, com um visto à
  direita assim que tem conteúdo.
- **`KeywordBadge.tsx`** — o marcador âmbar da palavra-chave de uma key word
  transformation. O leitor de ecrã ouve "Key word:" antes da palavra.
- **`SpeechToTextField.tsx`** — a resposta falada do Speaking: grava o
  microfone, envia o áudio para transcrição e mostra o texto numa caixa só de
  leitura.

### Áudio e tempo

- **`ExamAudioPlayer.tsx`** — o leitor dos exercícios de Listening, com limite
  de reproduções por ficheiro. Só um leitor toca de cada vez. `mediaPath` diz se
  o ficheiro é do exame ou do Progress Check, que têm pastas diferentes.
- **`examAudioSingleton.ts`** — o estado partilhado por todos os
  `ExamAudioPlayer` montados: qual está a tocar e quem pede a confirmação antes
  de trocar de leitor.
- **`ExerciseTimer.tsx`** — o temporizador de um exercício de Speaking, com os
  tempos do guião oficial. Ao chegar a zero chama `onExpire` uma única vez.
- **`ExerciseTimeUpNotice.tsx`** — a frase de transição que o examinador diz
  quando uma secção cronometrada acaba, com o aspecto de uma mensagem do bot.

### Outros

- **`SpidergramCard.tsx`** — o cartão de tópicos desenhado como spidergram:
  caixa central e uma caixa por tópico à volta, ligadas por linhas.
- **`AssessmentErrorPanel.tsx`** — o ecrã de erro: mensagem, data da próxima
  tentativa quando há período de espera, e botão para voltar ao dashboard. Não
  tem opção de repetir, porque o estado da sessão no servidor depois de uma
  falha não é conhecido com segurança.
- **`UnsupportedExerciseNotice.tsx`** — o aviso que fica no lugar de um
  exercício cujo `exercise_type` não tem componente.
