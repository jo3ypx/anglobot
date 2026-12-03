# `hooks/chat/assessment/`

As peças comuns às três avaliações — exame de nível, Progress Check e teste de
nivelamento. Nada aqui é de um fluxo só: quem conduz cada avaliação é a pasta
`exam/`, a `progress_check/` e o `hooks/onboarding/usePlacementFlow.ts`.

## Integridade

- **`useAssessmentGuard.ts`** — liga as protecções enquanto a avaliação decorre:
  mudar de separador ou de janela, sair do fullscreen ou ligar um segundo ecrã
  cancela a avaliação uma única vez, avisa o backend no endpoint de abandono do
  tipo de sessão e chama o `onAbandoned`. Enquanto está activo, põe a interface
  em inglês. A feature flag `exam_guard_disabled` desliga tudo.
- **`useBlockedInteractions.ts`** — bloqueia, enquanto a avaliação decorre, os
  atalhos de teclado, copiar, cortar e colar, o menu de contexto e a selecção de
  texto fora dos campos de escrita.
- **`blockedShortcuts.ts`** — a lista de atalhos bloqueados, em Windows, Linux e
  Mac. Função pura, usada pelo `useBlockedInteractions.ts`.
- **`fullscreenExitSuppression.ts`** — período de tolerância para a saída de
  fullscreen que o próprio browser provoca ao pedir uma permissão, como a do
  microfone. Quem vai pedir a permissão abre o período antes; o guard não conta
  essa saída como abandono.

## Decurso do módulo

- **`useModuleTimer.ts`** — o temporizador decrescente de um módulo, em
  segundos. Conta de 1 em 1 segundo, pára sozinho em 0 e é parado ao desmontar.
- **`useAudioPlays.ts`** — quantas vezes cada ficheiro de áudio já foi
  reproduzido no módulo. A contagem vive no fluxo, e não no componente do
  exercício, para sair de um exercício e voltar não a repor.
- **`useAnswersPersistence.ts`** — grava as respostas do módulo no servidor ao
  avançar de exercício e ao fechar ou recarregar a página. O envio de fecho usa
  `keepalive` através do `authFetch`, para levar o cabeçalho de autenticação.

## Depois de um refresh

- **`assessmentSessionStorage.ts`** — os marcadores que dizem se a página foi
  aberta pela aplicação ou por um refresh, se já existe sessão no servidor e se
  há um resultado por fechar. É com eles que o `useChatSession.ts` decide entre
  recomeçar, repor o resultado ou voltar ao dashboard.

## Utilitários

- **`assessmentUtils.ts`** — funções sem estado partilhadas pelas avaliações por
  módulos: o nome de apresentação de um módulo, a saída de fullscreen, a espera
  entre mensagens e o pedido com repetição automática em falhas de rede e 5xx.
