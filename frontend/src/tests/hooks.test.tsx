/**
 * src/tests/hooks.test.tsx
 *
 * Testes para hooks críticos.
 */

import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderHook, act } from "@testing-library/react";

// O Vitest executa vi.mock antes dos imports; o mock aplica-se a todos os
// testes deste ficheiro.
// Uma só função para todos os renders, como o useAuthFetch verdadeiro.
const { stableAuthFetch } = vi.hoisted(() => ({
  stableAuthFetch: vi.fn(),
}));
vi.mock("../hooks/auth/useAuthFetch", () => ({
  useAuthFetch: () => stableAuthFetch,
}));
stableAuthFetch.mockResolvedValue({ ok: true, json: () => ({}) });

/* ─── usePWA ───────────────────────────────────────────────────────────────── */

describe("usePWA", () => {
  beforeEach(() => {
    // Reset navigator.userAgent mock
    Object.defineProperty(navigator, "userAgent", {
      writable: true,
      value: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120",
    });
  });

  it("detects desktop environment", async () => {
    const { usePWA } = await import("../../src/hooks/pwa/usePWA");
    const { result } = renderHook(() => usePWA());

    expect(result.current.environment).toBe("desktop");
    expect(result.current.isMobile).toBe(false);
    expect(result.current.canInstall).toBe(false);
  });

  it("detects mobile browser", async () => {
    Object.defineProperty(navigator, "userAgent", {
      writable: true,
      value:
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Safari/604.1",
    });

    const { usePWA } = await import("../../src/hooks/pwa/usePWA");
    const { result } = renderHook(() => usePWA());

    expect(result.current.isMobile).toBe(true);
    expect(result.current.isIOS).toBe(true);
    expect(result.current.environment).toBe("mobile-browser");
    expect(result.current.canInstall).toBe(true);
  });
});

/* ─── useAssessmentGuard ───────────────────────────────────────────────────── */

describe("useAssessmentGuard", () => {
  it("does not call abandon when inactive", async () => {
    const { useAssessmentGuard } =
      await import("../hooks/chat/assessment/useAssessmentGuard");
    const onAbandoned = vi.fn();

    renderHook(() =>
      useAssessmentGuard({
        active: false,
        sessionId: null,
        onAbandoned,
      }),
    );

    // Simular visibilitychange
    Object.defineProperty(document, "hidden", { writable: true, value: true });
    document.dispatchEvent(new Event("visibilitychange"));

    expect(onAbandoned).not.toHaveBeenCalled();
  });

  it("calls abandon on visibilitychange when active", async () => {
    const { useAssessmentGuard } =
      await import("../hooks/chat/assessment/useAssessmentGuard");
    const onAbandoned = vi.fn();

    // Em DEV, o guard ignora visibilitychange (só avisa na consola); o
    // Vitest corre com DEV a true, por isso o teste força DEV a false.
    const originalDev = import.meta.env.DEV;
    (import.meta.env as { DEV: boolean }).DEV = false;

    try {
      const { result } = renderHook(() =>
        useAssessmentGuard({
          active: true,
          sessionId: 1,
          onAbandoned,
        }),
      );

      // O guard só arranca depois do `arm()`, que é onde a feature flag desta
      // avaliação é lida; `active` sozinho não o liga.
      await act(async () => {
        result.current.arm();
      });

      Object.defineProperty(document, "hidden", { writable: true, value: true });
      document.dispatchEvent(new Event("visibilitychange"));

      await act(async () => {
        await new Promise((r) => setTimeout(r, 50));
      });

      expect(onAbandoned).toHaveBeenCalledWith("visibility_lost");
    } finally {
      (import.meta.env as { DEV: boolean }).DEV = originalDev;
    }
  });

  it("forgets the armed decision when the assessment ends", async () => {
    const { useAssessmentGuard } =
      await import("../hooks/chat/assessment/useAssessmentGuard");
    const onAbandoned = vi.fn();

    const originalDev = import.meta.env.DEV;
    (import.meta.env as { DEV: boolean }).DEV = false;

    try {
      const { result, rerender } = renderHook(
        ({ active }: { active: boolean }) =>
          useAssessmentGuard({ active, sessionId: 1, onAbandoned }),
        { initialProps: { active: true } },
      );

      await act(async () => {
        result.current.arm();
      });

      // Fim da avaliação: `active` desce, e com ele a decisão da flag.
      rerender({ active: false });
      // Avaliação seguinte, sem `arm()`: o guard não pode arrancar com a
      // leitura da anterior.
      rerender({ active: true });

      Object.defineProperty(document, "hidden", { writable: true, value: true });
      document.dispatchEvent(new Event("visibilitychange"));

      await act(async () => {
        await new Promise((r) => setTimeout(r, 50));
      });

      expect(onAbandoned).not.toHaveBeenCalled();
    } finally {
      (import.meta.env as { DEV: boolean }).DEV = originalDev;
    }
  });

  it("puts the interface in English for the whole assessment, armed or not", async () => {
    // A língua da prova e as protecções são coisas diferentes: desligar o ecrã
    // inteiro por uma flag de demonstração não traduz o exame. Presa ao
    // `arm()`, a interface voltava ao português dentro da prova.
    const { useAssessmentGuard } =
      await import("../hooks/chat/assessment/useAssessmentGuard");
    const { getActiveLanguage, setProfileLanguage } =
      await import("../i18n/language");

    setProfileLanguage("pt-PT");
    expect(getActiveLanguage()).toBe("pt-PT");

    const { rerender, unmount } = renderHook(
      ({ active }: { active: boolean }) =>
        useAssessmentGuard({ active, sessionId: 1, onAbandoned: vi.fn() }),
      { initialProps: { active: true } },
    );

    // Sem `arm()`: as protecções não arrancaram, e a prova está em inglês.
    expect(getActiveLanguage()).toBe("en-GB");

    // Fim da avaliação: a língua da conta volta, e é nela que o modal de
    // resultado é desenhado.
    rerender({ active: false });
    expect(getActiveLanguage()).toBe("pt-PT");

    unmount();
    setProfileLanguage(null);
  });
});

/* ─── canStartExam ─────────────────────────────────────────────────────────── */

describe("canStartExam", () => {
  it("returns true for desktop", async () => {
    const { canStartExam } = await import("../../src/hooks/pwa/usePWA");
    expect(canStartExam("desktop")).toBe(true);
  });

  it("returns true for mobile-pwa", async () => {
    const { canStartExam } = await import("../../src/hooks/pwa/usePWA");
    expect(canStartExam("mobile-pwa")).toBe(true);
  });

  it("returns false for mobile-browser", async () => {
    const { canStartExam } = await import("../../src/hooks/pwa/usePWA");
    expect(canStartExam("mobile-browser")).toBe(false);
  });
});
