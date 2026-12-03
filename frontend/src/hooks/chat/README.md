# `hooks/chat/`

Hooks e módulos do ecrã de chat (`components/chat/ChatInterface.tsx`), que serve
a lição, o free talk, o placement, o exame de nível, o Progress Check e a aula
de exercícios do Practice. Na raiz ficam as peças partilhadas por todos os
modos; cada modo tem a sua pasta. Os módulos sem React (funções puras, tipos,
textos) vivem ao lado do fluxo que os usa.

## Raiz — partilhado por todos os modos

- **`useChatSession.ts`** — Modo do chat e contexto da sessão, derivados do URL e do estado da navegação: ids da unidade e do step, variante, revisão e prática. Nas lições, pede o contexto do step. Depois de um refresh, decide se o exame ou o Progress Check voltam ao dashboard.
- **`useChatMessages.ts`** — Mensagens do chat e envio ao modelo (`POST /api/chat/`): histórico, caixa de texto e carregamento (free talk; mensagens de abertura do placement, do exame e do Progress Check).
- **`chatMessageParsing.ts`** — Funções puras que limpam e formatam a resposta do modelo.
- **`useChatSend.ts`** — O que acontece ao enviar: a resposta do placement ou a mensagem do free talk.
- **`useChatOpening.ts`** — A abertura do placement (mensagens fixas e botões) e do free talk (saudação gerada, no tema quando há um).
- **`useWideLayout.ts`** — O layout largo (conversa ao lado da tarefa numa coluna; nomes na barra dos steps).
- **`useChatUserProfile.ts`** — Perfil usado no chat: avatar, nomes, língua nativa, voz do bot e variante activa da conta.
- **`useChatSpeechToText.ts`** — Resposta por voz na caixa de texto: grava e transcreve no servidor; o texto fica na caixa para o aluno rever.
- **`useExitModal.ts`** — Modal de saída: textos de cada modo e o destino ao confirmar.
- **`useChatBlockGate.ts`** — A porta das conversas: lê `GET /api/chat/block-status/` antes de se entrar numa (um step do roadmap, um exercício do Practice, o free talk), para os cartões barrarem a entrada em vez de deixarem o aluno chegar ao chat. Um pedido falhado não barra nada.
- **`readyOptionMessages.ts`** — As respostas do bot aos botões "I'm ready" / "Give me a moment", desenhadas pelo `components/chat/ReadyGate.tsx` e fora do histórico de mensagens.

## `lesson/` — lição

- **`useScriptLesson.ts`** — O estado de um step com guião: os eventos e o momento do step tal como o servidor os guarda. Envia as acções do aluno (incluindo correcção, parte oral e texto, que recebem do servidor o evento actualizado), abre com `begin` (um step por concluir recomeça do início; um concluído mostra a conversa gravada, só de leitura), recarrega o estado com `start` num 409, e mostra um aviso quando uma acção falha, sem apagar a conversa.
- **`useAsideConversation.ts`** — A conversa ao lado da tarefa; o `useAsideToggle` serve também a aula do Practice.
- **`lessonSteps.ts`** — Ordem dos steps, steps da unidade e concluídos, estado de cada um na barra e step seguinte (funções puras).
- **`useLessonCompletion.ts`** — Steps da unidade, se está em construção, e steps já concluídos; ao concluir, marca o step no roadmap (é o que desbloqueia o Practice) e abre o modal.
- **`useReadingRecording.ts`** — Gravação do aluno a ler o texto do Reading, para ouvir depois (ligação do `lib/readingRecorder.ts` ao React e ao browser).

## `free_talk/` — conversa livre

- **`useFreeTalk.ts`** — Sugestões de resposta, mudança de tema pelos interesses do aluno e conversa bloqueada.
- **`useFreeTalkConversation.ts`** — Liga esses painéis à conversa e abre o modal de saída quando a conversa fica bloqueada.

## `practice_bank/` — aula de exercícios do Practice

- **`usePracticeBankLesson.ts`** — A aula: cada exercício do banco, a fala de abertura, as respostas às mensagens (presas ao exercício actual) e o fecho depois da correcção final, por `POST /api/practice/bank/lesson-turn/`.
- **`useOutOfView.ts`** — Se o cartão do exercício saiu da área de scroll, e para que lado: decide o chip "Voltar ao exercício".

## `assessment/` — comum às avaliações

- **`useAssessmentGuard.ts`** — Integridade do exame, do Progress Check e do placement: mudar de separador ou de janela, sair do fullscreen ou ligar outro ecrã cancela a avaliação.
- **`useBlockedInteractions.ts`** e **`blockedShortcuts.ts`** — Atalhos de teclado, copiar e colar, menu de contexto e selecção de texto bloqueados durante uma avaliação.
- **`fullscreenExitSuppression.ts`** — Tolerância para a saída de fullscreen que o próprio browser provoca ao pedir uma permissão (o microfone).
- **`useModuleTimer.ts`** — Temporizador decrescente de um módulo.
- **`useAudioPlays.ts`** — Reproduções de cada áudio no módulo, fora do componente do exercício, para sair e voltar não repor a contagem.
- **`useAnswersPersistence.ts`** — Gravação das respostas ao avançar de exercício e ao fechar a página.
- **`assessmentSessionStorage.ts`** — Marcadores de navegação intencional, sessão iniciada e resultado pendente, usados depois de um refresh.
- **`assessmentUtils.ts`** — `fetchWithRetry`, saída do fullscreen e rótulos dos módulos.

## `exam/` — exame de nível

- **`useExamFlow.ts`** — O fluxo: quatro módulos, cada um com introdução, confirmação, exercícios com tempo e pontuação no backend; resultado final num modal.
- **`useExamIntro.ts`** — Mensagens do bot antes de cada módulo.
- **`useExamResume.ts`** — Arranque ao abrir a rota e reposição do resultado depois de um refresh.
- **`examRequests.ts`** — Pontuação de cada módulo e conclusão do exame, com repetição em falhas de rede.
- **`examMessages.ts`** e **`examTypes.ts`** — Textos, prompts e tipos.

## `progress_check/` — Progress Check

- **`useProgressCheckFlow.ts`** — O fluxo: quatro módulos com introdução, confirmação, exercícios com tempo e pontuação; resultado num modal.
- **`useProgressCheckIntro.ts`** — Mensagens do bot antes de cada módulo.
- **`useProgressCheckResume.ts`** — Arranque ao abrir a rota e reposição do resultado depois de um refresh.
- **`progressCheckMessages.ts`** e **`progressCheckTypes.ts`** — Textos, prompts e tipos.
