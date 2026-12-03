# `hooks/onboarding/`

Hooks dos passos do onboarding e do placement test.

- **`useOnboarding.ts`** — Acesso ao contexto do onboarding (`context/OnboardingContext.tsx`), com os dados dos passos em memória.
- **`useAvatarNameForm.ts`** — Passo do avatar e do nome: dados já existentes no servidor, validação e avanço.
- **`useOnboardingCompletion.ts`** — Grava no servidor o que foi escolhido nos passos, depois do placement, e segue para o dashboard.
- **`usePlacement.ts`** — Estado e pedidos do placement test (começar, responder) e conclusão por tempo esgotado.
- **`usePlacementFlow.ts`** — O placement no chat: botões de arranque, fullscreen e guarda de integridade, temporizador de 20 minutos, envio das respostas e mensagens de erro. Recebe o estado de `usePlacement`; o `ChatInterface` usa os dois.
- **`usePlacementResultModals.ts`** — No fim do teste, o modal "a calcular" e depois o do nível estimado.
- **`placementHelpers.ts`** — Funções puras: normalização da resposta e ordem aleatória das opções.
