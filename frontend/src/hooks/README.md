# `hooks/`

Hooks React, organizados por área. Concentram as chamadas à API, a lógica e o
estado; os componentes em `components/` e `pages/` ficam de apresentação.
Cada pasta tem o seu README.

- **`auth/`** — Sessão e pedidos autenticados (`useAuth`, `useAuthFetch`) e o formulário de registo.
- **`chat/`** — O ecrã de chat e os seus modos: lição, free talk, placement, exame de nível, Progress Check e aula de exercícios do Practice.
- **`dashboard/`** — Dados das secções do dashboard (roadmap, Practice, perfil, barra lateral), com as mesmas pastas de `components/dashboard/`.
- **`onboarding/`** — Passos do onboarding e o placement test.
- **`i18n/`** — Tradução da interface (`useTranslation`).
- **`pwa/`** — Ambiente de execução (browser, móvel, app instalada) e instalação.
- **`study/`** — O relógio que conta o tempo de estudo e as rotas em que ele corre.
- **`system/`** — Feature flags do servidor.
- **`ui/`** — Comportamento de interface sem dados: a animação dos modais e o
  foco preso num diálogo.
