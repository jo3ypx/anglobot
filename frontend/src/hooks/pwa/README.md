# `hooks/pwa/`

Hooks da aplicação instalada: em que ambiente é que ela está a correr, e como
se instala.

## Ficheiros

- **`usePWA.ts`** — Deteta o ambiente de execução (browser normal em desktop vs. PWA instalada).
- **`useInstallPrompt.ts`** — Guarda o `beforeinstallprompt` do browser e devolve-o como uma função, para haver um botão de instalar. Fica inactivo no Safari, que não dispara o evento.
