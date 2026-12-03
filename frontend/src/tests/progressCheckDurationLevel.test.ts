/**
 * src/tests/progressCheckDurationLevel.test.ts
 *
 * O nível que o fluxo do Progress Check usa nas durações
 * (hooks/chat/progress_check/useProgressCheckFlow.ts).
 *
 * A rota é `/progress-check/:unitId` e não traz nível, pelo que o `level`
 * chega vazio. O fluxo resolve-o pelo prefixo do código da unidade e tem de
 * passar **o resolvido** às mensagens de abertura e de transição: com o vazio,
 * a procura na tabela caía no valor de recurso e elas anunciavam quinze
 * minutos por módulo em todos os níveis, enquanto o cronómetro contava o tempo
 * verdadeiro.
 *
 * O teste olha para o nível com que `useProgressCheckIntro` é chamado, porque
 * é aí que a ligação se faz ou se perde. A tabela das durações é verificada à
 * parte, no fim.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, renderHook } from "@testing-library/react";
import { useProgressCheckFlow } from "../hooks/chat/progress_check/useProgressCheckFlow";
import { getProgressCheckModuleDuration } from "../lib/progressCheckDurations";
import type { ProgressCheckFlowParams } from "../hooks/chat/progress_check/progressCheckTypes";

const { introSpy } = vi.hoisted(() => ({ introSpy: vi.fn() }));

vi.mock("../hooks/chat/progress_check/useProgressCheckIntro", () => ({
  useProgressCheckIntro: (params: { level: string }) => {
    introSpy(params);
    return { showModuleIntro: vi.fn(), showModuleTransition: vi.fn() };
  },
}));

vi.mock("../hooks/chat/progress_check/useProgressCheckResume", () => ({
  useProgressCheckResume: () => ({}),
}));

vi.mock("../hooks/auth/useAuthFetch", () => ({ useAuthFetch: () => vi.fn() }));

vi.mock("../hooks/pwa/usePWA", () => ({
  usePWA: () => ({ environment: "browser" }),
  hasFullscreenAPI: () => true,
}));

vi.mock("../hooks/chat/assessment/useAssessmentGuard", () => ({
  useAssessmentGuard: () => ({
    requestFullscreen: vi.fn(),
    fullscreenAvailable: true,
    arm: vi.fn(),
    abandonOnExit: vi.fn(),
  }),
}));

vi.mock("../hooks/chat/assessment/useAnswersPersistence", () => ({
  useAnswersPersistence: () => ({ answers: {}, setAnswers: vi.fn(), clearAnswers: vi.fn() }),
}));

vi.mock("../hooks/dashboard/shared/useProfileSync", () => ({
  notifyUnitCompleted: vi.fn(),
}));

/** Os parâmetros mínimos do fluxo; só o nível e o código da unidade variam. */
const params = (level: string, unitCode: string): ProgressCheckFlowParams =>
  ({
    isProgressCheckMode: true,
    unitCode,
    variant: "UK",
    level,
    unitLabel: "Unit 1 — Progress Check",
    unitOrder: 1,
    setMessages: vi.fn(),
    setIsLoading: vi.fn(),
    callLLM: vi.fn(),
    chatMode: "progress_check",
    unitId: "1",
    firstName: "Ana",
    timer: {
      start: vi.fn(),
      stop: vi.fn(),
      reset: vi.fn(),
      secondsLeft: 0,
      totalSeconds: 0,
    },
    resetAudioPlays: vi.fn(),
  }) as unknown as ProgressCheckFlowParams;

beforeEach(() => introSpy.mockClear());
afterEach(cleanup);

describe("o nível das durações do Progress Check", () => {
  it("passes the level resolved from the unit code when the route brings none", () => {
    renderHook(() => useProgressCheckFlow(params("", "B2_U3")));

    expect(introSpy).toHaveBeenCalledWith(
      expect.objectContaining({ level: "B2" }),
    );
  });

  it("keeps the level it was given when the route brings one", () => {
    renderHook(() => useProgressCheckFlow(params("C1", "C1_U2")));

    expect(introSpy).toHaveBeenCalledWith(
      expect.objectContaining({ level: "C1" }),
    );
  });

  it("never announces the fallback duration for a level that has a real one", () => {
    // O que o defeito produzia: quinze minutos por módulo, em todos. O B2 não
    // tem um único módulo de quinze, e é isso que torna o engano visível.
    const b2 = ["listening", "reading_use_of_english", "writing", "speaking"].map(
      (mod) => getProgressCheckModuleDuration(mod, "B2"),
    );

    expect(b2).toEqual([16, 26, 14, 8]);
    expect(getProgressCheckModuleDuration("listening", "")).toBe(15);
  });
});
