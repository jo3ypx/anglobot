# `hooks/chat/exam/`

O exame de nível: quatro módulos — Listening, Reading & Use of English, Writing
e Speaking — cada um com mensagens no chat, ecrã de confirmação, exercícios com
tempo limite e pontuação no backend. As pontuações de módulo não aparecem na
conversa; o resultado final aparece num modal.

- **`useExamFlow.ts`** — o fluxo inteiro. A introdução do primeiro módulo é
  mostrada sem criar sessão; o primeiro "I'm ready" pede fullscreen, cria a
  sessão, liga o guard de integridade e inicia o temporizador. No fim de cada
  módulo pontua e passa ao seguinte; no último, conclui o exame.
- **`useExamIntro.ts`** — as mensagens do bot antes de cada módulo: as regras
  gerais e a duração antes do primeiro, as regras do módulo nos seguintes, e a
  pergunta de confirmação que termina no ecrã de "I'm ready".
- **`useExamResume.ts`** — arranca o exame ao abrir a rota e, depois de um
  refresh, repõe o resultado guardado em vez de arrancar outra vez.
- **`examRequests.ts`** — os dois pedidos do fim de módulo: pontuar o módulo e
  concluir o exame, ambos com repetição automática em falhas de rede e 5xx.
- **`examMessages.ts`** — os textos fixos, os prompts enviados ao modelo e o
  contexto de lição de cada módulo. Só funções puras e constantes.
- **`examTypes.ts`** — os tipos públicos do exame: exercício, momento do fluxo,
  resultado, e os parâmetros e o objecto devolvido pelo `useExamFlow.ts`.
