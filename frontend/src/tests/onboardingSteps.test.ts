/**
 * src/tests/onboardingSteps.test.ts
 *
 * Prende a ordem dos cinco passos da configuração inicial
 * (lib/onboardingSteps.ts) e as cinco rotas do `App.tsx` que ficaram escritas
 * à mão: são JSX, uma por página carregada com `React.lazy`, e é este teste
 * que garante que não divergem da lista.
 */
import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import {
  ONBOARDING_STEPS,
  ONBOARDING_STEP_INDEX,
  FIRST_ONBOARDING_STEP,
} from "../lib/onboardingSteps";

describe("ONBOARDING_STEPS", () => {
  it("são cinco, pela ordem em que o aluno os percorre", () => {
    expect([...ONBOARDING_STEPS]).toEqual([
      "native-language",
      "avatar-name",
      "english-variant",
      "voice-selection",
      "interests",
    ]);
  });

  it("a posição de cada passo é a sua ordem na lista", () => {
    ONBOARDING_STEPS.forEach((step, index) => {
      expect(ONBOARDING_STEP_INDEX[step]).toBe(index);
    });
    expect(ONBOARDING_STEP_INDEX["nao-existe"]).toBeUndefined();
  });

  it("o primeiro passo é o destino do /onboarding", () => {
    expect(FIRST_ONBOARDING_STEP).toBe(ONBOARDING_STEPS[0]);
  });
});

describe("as rotas do App.tsx", () => {
  it("declaram os cinco passos pela ordem da lista", () => {
    const fonte = readFileSync(resolve(__dirname, "../App.tsx"), "utf-8");
    /**
     * Os caminhos das rotas declaradas dentro do bloco do /onboarding. O
     * próprio "/onboarding" fica de fora: começa por barra, e os passos são
     * caminhos relativos a ele.
     */
    const bloco = fonte.slice(
      fonte.indexOf('<Route path="/onboarding"'),
      fonte.indexOf("Teste de nivelamento adaptativo"),
    );
    const caminhos = [...bloco.matchAll(/<Route path="([^"]+)"/g)]
      .map((m) => m[1])
      .filter((caminho) => !caminho.startsWith("/"));
    expect(caminhos).toEqual([...ONBOARDING_STEPS]);
  });
});
