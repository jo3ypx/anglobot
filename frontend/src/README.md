# `src/` — frontend do AngloBot

Código-fonte da aplicação React (Vite + TypeScript). A configuração do
projecto fica um nível acima, em `frontend/` (`vite.config.ts`,
`vitest.config.ts`, `eslint.config.js` e os `tsconfig`), descrita no
`frontend/README.md`.

Cada pasta tem o seu `README.md` com o que lá vive, ficheiro a ficheiro.

## Ficheiros

- **`App.tsx`** — o router raiz: todas as rotas públicas, protegidas, de
  onboarding e do dashboard. Monta também as peças que correm em toda a app:
  o bloqueio do botão back, o silêncio do áudio ao mudar de página, o relógio
  de estudo e o título do documento.
- **`main.tsx`** — o ponto de entrada do Vite, que monta o `App` no DOM.
- **`types.ts`** — os tipos de domínio que mais do que um ficheiro sem relação
  entre si partilha. Os tipos de props de um componente ficam junto dele.
- **`global.css`** — os estilos globais (Tailwind e tema) e as classes que
  vários componentes partilham. A fonte e as bandeiras vêm de pacotes
  empacotados com a app: nenhuma página contacta um CDN.

## Pastas

- **`components/`** — os componentes de interface, por área da app: o chat e
  as avaliações, o dashboard, o onboarding, a autenticação e as peças comuns.
- **`pages/`** — as páginas montadas pelas rotas do `App.tsx`.
- **`hooks/`** — os hooks React, por área. É aqui que vivem os pedidos ao
  servidor e o estado de cada ecrã.
- **`context/`** — os contextos React da autenticação e do onboarding.
- **`lib/`** — funções e estado de módulo sem React: o cliente da API, o
  relógio de estudo, a gravação da leitura, o histórico do browser e as
  regras partilhadas.
- **`i18n/`** — as traduções da interface, nas cinco línguas, e a língua
  activa.
- **`assets/`** — as imagens importadas pelo código.
- **`tests/`** — os testes automáticos (Vitest).
