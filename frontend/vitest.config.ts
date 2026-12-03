/**
 * frontend/vitest.config.ts
 *
 * Configuração do Vitest: os testes correm em jsdom, com o `src/tests/setup.ts`
 * carregado antes de cada ficheiro e o CSS desligado. A verificação de tipos
 * usa o `tsconfig.test.json`, e a cobertura mede só `src/`.
 */
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import { resolve } from "path";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    globals: true,
    // Sem `pool` nem `isolate`: o Vitest sugere `pool: "vmThreads"` ou
    // `isolate: false` para não criar o jsdom uma vez por ficheiro, e as duas
    // opções foram medidas. O `vmThreads` corre cada ficheiro num contexto de
    // VM cujos globais não são os do jsdom: `performance` fica sem
    // `getEntriesByType` e `location` deixa de poder ser redefinido, o que
    // impede tabSync.test.ts e placementQuestion.test.tsx de substituírem o
    // que o browser faz. O `isolate: false` partilha módulos entre ficheiros,
    // e os módulos com estado ao nível do ficheiro (noticeStore, audioBus,
    // studyClock) deixariam de arrancar limpos em cada um. A suite leva cerca
    // de 13 segundos numa máquina livre: a fidelidade do ambiente vale mais do
    // que os 3 que se poupavam.
    // O limite por teste é de 15 segundos, e não os 5 que o Vitest traz. Três
    // ficheiros carregam o componente por `await import()` dentro do próprio
    // teste — ScriptLessonView em scriptFocus.test.tsx e em
    // scriptStepStart.test.tsx, PracticeExerciseBlock em
    // practiceBank.test.tsx — e o primeiro teste de cada um paga o grafo de
    // módulos inteiro dentro do seu orçamento de tempo; os seguintes
    // encontram-no já em memória. São os grafos maiores da aplicação (o
    // ChatInterface sozinho dá um pedaço de 557 kB), e numa máquina carregada,
    // onde a suite chega aos 29 segundos, esse arranque sozinho passa dos 5. Os
    // 15 segundos deixam folga para ele sem deixar de apanhar um teste que
    // fique pendurado.
    testTimeout: 15_000,
    setupFiles: ["./src/tests/setup.ts"],
    css: false,
    // Usa o tsconfig de testes que tem os types correctos (node, vitest/globals)
    // e o path alias @/ configurado
    typecheck: {
      tsconfig: "./tsconfig.test.json",
    },
    // A medição não entra no `npm run test:run`: corre-se com
    // `npm run test:coverage`, ou pelo `-Cobertura` do correr-testes.ps1.
    coverage: {
      provider: "v8",
      reporter: ["text", "lcov"],
      include: ["src/**/*.{ts,tsx}"],
      // `src/tests/**` é a pasta dos testes: medir a cobertura deles dá sempre
      // perto de 100% e não diz nada sobre o que está protegido. O `main.tsx`
      // monta a aplicação no DOM do browser e não tem lógica para cobrir.
      exclude: ["src/tests/**", "src/**/*.d.ts", "src/main.tsx"],
    },
  },
  resolve: {
    alias: {
      "@": resolve(import.meta.dirname, "./src"),
    },
  },
});
