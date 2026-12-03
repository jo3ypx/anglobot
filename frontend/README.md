# AngloBot — Frontend

Aplicação React (Vite + TypeScript + Tailwind) do AngloBot, a app de
aprendizagem de inglês com IA. Para a estrutura do código, ver
`src/README.md` e o `README.md` de cada sub-pasta dentro de `src/`.

## Requisitos

- Node.js
- Backend Django a correr em `http://127.0.0.1:8000` (ver `vite.config.ts`
  — o proxy de `/api` e `/media` aponta para lá em desenvolvimento).

## Configuração

```bash
cp .env.example .env
npm install
```

Os valores por omissão em `.env.example` já funcionam em desenvolvimento
sem alterações. Ver comentários no próprio ficheiro para os valores de
produção.

## Scripts

| Comando | O que faz |
|---|---|
| `npm run dev` | Arranca o servidor de desenvolvimento (Vite). |
| `npm run build` | `tsc -b` (verifica tipos) seguido de `vite build`. |
| `npm run lint` | Corre o ESLint sobre o projecto. |
| `npm run preview` | Serve localmente o build de produção. |
| `npm run test` | Corre os testes (Vitest) em modo watch. |
| `npm run test:run` | Corre os testes uma vez (CI). |
| `npm run test:coverage` | Corre os testes com relatório de cobertura. |

## Configuração do projecto

| Ficheiro | O que define |
|---|---|
| `vite.config.ts` | Compilação, alias `@`, service worker do PWA e o proxy para o Django em desenvolvimento. |
| `vitest.config.ts` | Ambiente jsdom dos testes, ficheiro de arranque e relatório de cobertura. |
| `eslint.config.js` | Regras do ESLint para TypeScript e React. |
| `tsconfig.json` e derivados | `tsconfig.app.json` (código), `tsconfig.node.json` (`vite.config.ts`), `tsconfig.test.json` (testes). |

## Stack

React 19 + TypeScript + Vite + Tailwind CSS v4 + React Router + Vitest,
com PWA (`vite-plugin-pwa`) e hCaptcha no fluxo de auth.
