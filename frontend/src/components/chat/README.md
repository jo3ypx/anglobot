# `components/chat/`

O ecrã de chat, partilhado por todos os modos de conversa: lição com guião,
teste de nivelamento, exame de nível, Progress Check, free talk e aula de
exercícios do Practice. Quem decide o modo é a propriedade `purpose` do
`ChatInterface`; o estado de cada modo vive em `hooks/chat/`.

## Ficheiros

- **`ChatInterface.tsx`** — o componente principal: liga o modo pedido ao hook
  respectivo e desenha as mensagens, a tarefa e o rodapé.
- **`ChatHeader.tsx`** — o cabeçalho: título, progresso ou temporizador, botão
  que reabre o painel da lição, botão de fechar e, nas lições, a barra de
  steps.
- **`chatHeaderState.ts`** — funções puras que decidem o que o cabeçalho
  mostra em cada modo (título, barra de progresso, botão de saída,
  temporizador).
- **`ChatInput.tsx`** — a caixa de resposta da lição e do free talk: texto,
  enviar e resposta por voz.
- **`ChatInputFooter.tsx`** — o rodapé da lição, do free talk e da aula de
  exercícios: botão de dica e caixa de texto, com placeholder próprio na aula.
- **`ChatMessage.tsx`** — uma mensagem, do aluno ou do bot, com o áudio
  embutido quando existe.
- **`markdownComponents.tsx`** — a configuração de markdown das bolhas,
  partilhada pelo `ChatMessage` e pelo `ChatInterface`.
- **`TypingIndicator.tsx`** — os três pontos animados enquanto se espera pela
  resposta do bot.
- **`ReadyOptions.tsx`** — o par de botões de começar e de pedir mais tempo.
- **`ChatBlockedModal.tsx`** — o aviso de conta bloqueada, com o motivo e a hora
  do fim. Aparece em qualquer cartão que abra um chat, porque o bloqueio
  fecha-os todos (`hooks/chat/useChatBlockGate.ts`).
- **`ReadyGate.tsx`** — a porta de arranque: esses botões mais as respostas do
  bot que eles provocam, por baixo deles. É o que a lição, o placement, o
  exame, o Progress Check e a aula do Practice montam, com um desfecho por
  clique (`ReadyGateOutcome`).
- **`NoticeRegion.tsx`** — a região dos avisos que não interrompem
  (`lib/noticeStore.ts`), junto ao topo do ecrã.
- **`ReviewModeNotice.tsx`** — a faixa que diz que a conversa mostrada é a
  gravada e não pode ser continuada.
- **`RefreshWarningBanner.tsx`** — o aviso de que recarregar a página perde o
  que está em curso.
- **`ExitChatModal.tsx`** — a confirmação de saída do chat.

## Pastas

- **`assessment/`** — o exame de nível, o Progress Check e o placement: os
  exercícios de cada módulo, os resultados e os modais partilhados. As props de
  um exercício são sempre as mesmas, por isso estão escritas uma vez só:
  `assessment/shared/exerciseProps.ts` tem as partes comuns aos dois modos, e
  `assessment/exam/exerciseProps.ts` e
  `assessment/progress_check/exerciseProps.ts` juntam-lhes o tipo de exercício
  de cada um. Em
  `assessment/shared/ui/` ficam as peças visuais que o exame, o Progress Check
  e o banco do Practice usam em comum: `InlineGapInput` (a lacuna escrita
  embutida numa frase, com o tamanho do texto à volta, contorno de foco visível
  e 44 px de altura), `KeywordBadge` (o marcador da palavra-chave de uma key
  word transformation, com "Key word:" para o leitor de ecrã), `SpidergramCard`
  (o cartão de tópicos), `SpeechToTextField` (gravar e transcrever; o aviso
  opcional `onRecordingChange` serve o relógio do long turn do Practice),
  `ReferenceSplit` e `StickyExerciseBar`.
- **`lesson/`** — a lição com guião: a barra de steps, o modal de conclusão e,
  em `lesson/script/`, a conversa desenhada a partir dos eventos do servidor.
  Ver o README dessa pasta.
- **`free_talk/`** — a conversa livre: as sugestões de resposta e as acções da
  tira por baixo da mensagem do bot.
- **`practice/`** — `PracticeLessonItem.tsx`, um exercício da aula de
  exercícios do Practice (`ChatInterface` com `purpose="practice-bank"`, rota
  `/practice/:skill/exercises`): a fala de abertura do bot, o cartão do
  exercício (`components/dashboard/practice/bank/`) com o cabeçalho preso ao
  topo, e a conversa sobre esse exercício. O estado da aula está em
  `hooks/chat/practice_bank/`.
