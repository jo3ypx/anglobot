# `hooks/chat/progress_check/`

O Progress Check de uma unidade: quatro módulos — Listening, Reading & Use of
English, Writing e Speaking — com introdução no chat, ecrã de confirmação,
exercícios com tempo limite e pontuação. O tom é formativo: não certifica
nenhum nível.

- **`useProgressCheckFlow.ts`** — o fluxo inteiro. A introdução do primeiro
  módulo é mostrada sem criar sessão; o primeiro "I'm ready" pede fullscreen,
  cria a sessão, liga o guard de integridade e inicia o temporizador. Os erros
  de pedido ficam numa mensagem traduzida mostrada na própria página.
- **`useProgressCheckIntro.ts`** — as mensagens do bot antes de cada módulo e a
  pergunta de confirmação que termina no ecrã de "I'm ready".
- **`useProgressCheckResume.ts`** — arranca o fluxo ao abrir a rota e, depois de
  um refresh, repõe o resultado guardado em vez de arrancar outra vez, o que
  criaria uma sessão nova.
- **`progressCheckMessages.ts`** — os textos fixos, os prompts enviados ao
  modelo e o contexto de lição de cada módulo. Só funções puras e constantes.
- **`progressCheckTypes.ts`** — os tipos públicos: momento do fluxo, resultado,
  e os parâmetros e o objecto devolvido pelo `useProgressCheckFlow.ts`.
