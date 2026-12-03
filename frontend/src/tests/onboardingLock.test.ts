/**
 * src/tests/onboardingLock.test.ts
 *
 * Marca de "onboarding a decorrer neste browser" (lib/onboardingLock.ts):
 * dono, validade e o que conta como conflito. O caso que importa é a marca
 * deixada por um separador fechado a meio do onboarding, que antes trancava
 * fora da autenticação todos os utilizadores seguintes nesse browser.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  STALE_MS,
  holdOnboardingActive,
  markOnboardingActive,
  onboardingActiveElsewhere,
  releaseOnboardingActive,
} from "../lib/onboardingLock";

/** Chave onde o separador que está no onboarding deixa a marca. */
const KEY = "anglobot_onboarding_active";
/** Chave com o identificador deste separador. */
const TAB_KEY = "anglobot_tab_id";

/** Marca escrita por outro separador, com a idade dada em milissegundos. */
const lockFromOtherTab = (ageMs: number) =>
  localStorage.setItem(KEY, JSON.stringify({ tab: "outro-separador", at: Date.now() - ageMs }));

describe("onboardingLock", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    vi.useRealTimers();
  });

  it("sem marca não há conflito", () => {
    expect(onboardingActiveElsewhere()).toBe(false);
  });

  it("a marca deste separador não é conflito", () => {
    markOnboardingActive();
    expect(localStorage.getItem(KEY)).toBeTruthy();
    expect(sessionStorage.getItem(TAB_KEY)).toBeTruthy();
    expect(onboardingActiveElsewhere()).toBe(false);
  });

  it("a marca recente de outro separador é conflito", () => {
    lockFromOtherTab(1000);
    expect(onboardingActiveElsewhere()).toBe(true);
  });

  it("a marca velha de outro separador é ignorada e apagada", () => {
    lockFromOtherTab(STALE_MS + 1000);
    expect(onboardingActiveElsewhere()).toBe(false);
    // o separador que a deixou já fechou: a marca não fica a trancar ninguém
    expect(localStorage.getItem(KEY)).toBeNull();
  });

  it("o valor antigo da marca não conta como conflito", () => {
    localStorage.setItem(KEY, "1");
    expect(onboardingActiveElsewhere()).toBe(false);
  });

  it("libertar só apaga a marca deste separador", () => {
    lockFromOtherTab(1000);
    releaseOnboardingActive();
    expect(localStorage.getItem(KEY)).toBeTruthy();

    markOnboardingActive();
    releaseOnboardingActive();
    expect(localStorage.getItem(KEY)).toBeNull();
  });

  it("o batimento renova a marca e a paragem liberta-a", () => {
    vi.useFakeTimers();
    const stop = holdOnboardingActive();
    const first = JSON.parse(localStorage.getItem(KEY) as string).at as number;

    vi.advanceTimersByTime(STALE_MS + 1000);
    const renewed = JSON.parse(localStorage.getItem(KEY) as string).at as number;
    expect(renewed).toBeGreaterThan(first);

    stop();
    expect(localStorage.getItem(KEY)).toBeNull();
  });
});
