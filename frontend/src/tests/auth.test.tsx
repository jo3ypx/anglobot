/**
 * src/tests/auth.test.tsx
 *
 * Testes para fluxos de autenticação e registo.
 */

import { describe, it, expect, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";

// useRegisterForm chama useNavigate(), por isso os hooks são renderizados
// dentro de um MemoryRouter.
const withRouter = ({ children }: { children: React.ReactNode }) => (
  <MemoryRouter>{children}</MemoryRouter>
);

/* ─── useRegisterForm ──────────────────────────────────────────────────────── */

describe("useRegisterForm — terms validation", () => {
  it("blocks submit if terms not accepted", async () => {
    // Mock do fetch
    const fetchMock = vi.spyOn(global, "fetch").mockResolvedValue(
      new Response(JSON.stringify({}), { status: 200 }),
    );

    const { useRegisterForm } = await import("../hooks/auth/useRegisterForm");
    const { renderHook, act } = await import("@testing-library/react");

    const { result } = renderHook(() => useRegisterForm(), {
      wrapper: withRouter,
    });

    // Setters e handleSubmit em act() separados: handleSubmit é um useCallback
    // com password, confirmPassword e termsAccepted nas dependências, por isso
    // result.current só fica actualizado depois do re-render.
    await act(async () => {
      result.current.setEmail("test@example.com");
      result.current.setPassword("Password123!");
      result.current.setConfirmPassword("Password123!");
    });

    await act(async () => {
      // Não aceitar termos
      await result.current.handleSubmit({ preventDefault: vi.fn() } as unknown as React.FormEvent);
    });

    // Deve ter erro de termos
    expect(result.current.generalError).toBeTruthy();
    expect(fetchMock).not.toHaveBeenCalled();

    fetchMock.mockRestore();
  });

  it("setTermsAccepted updates state", async () => {
    const { useRegisterForm } = await import("../hooks/auth/useRegisterForm");
    const { renderHook, act } = await import("@testing-library/react");

    const { result } = renderHook(() => useRegisterForm(), {
      wrapper: withRouter,
    });

    expect(result.current.termsAccepted).toBe(false);

    await act(async () => {
      result.current.setTermsAccepted(true);
    });

    expect(result.current.termsAccepted).toBe(true);
  });
});

/* ─── notifyLevelUpdated ───────────────────────────────────────────────────── */

describe("notifyLevelUpdated", () => {
  it("dispatches LEVEL_UPDATED_EVENT", async () => {
    const { notifyLevelUpdated, LEVEL_UPDATED_EVENT } = await import(
      "../hooks/dashboard/shared/useProfileSync"
    );

    const handler = vi.fn();
    window.addEventListener(LEVEL_UPDATED_EVENT, handler);

    notifyLevelUpdated({ newLevel: "B1", previousLevel: "A2" });

    expect(handler).toHaveBeenCalledTimes(1);
    const event = handler.mock.calls[0][0] as CustomEvent;
    expect(event.detail).toEqual({ newLevel: "B1", previousLevel: "A2" });

    window.removeEventListener(LEVEL_UPDATED_EVENT, handler);
  });
});

/* ─── notifyUnitCompleted ──────────────────────────────────────────────────── */

describe("notifyUnitCompleted", () => {
  it("dispatches UNIT_COMPLETED_EVENT", async () => {
    const { notifyUnitCompleted, UNIT_COMPLETED_EVENT } = await import(
      "../hooks/dashboard/shared/useProfileSync"
    );

    const handler = vi.fn();
    window.addEventListener(UNIT_COMPLETED_EVENT, handler);

    notifyUnitCompleted({ unitId: "A1_U1", nextUnitId: "A1_U2" });

    expect(handler).toHaveBeenCalledTimes(1);
    const event = handler.mock.calls[0][0] as CustomEvent;
    expect(event.detail).toEqual({ unitId: "A1_U1", nextUnitId: "A1_U2" });

    window.removeEventListener(UNIT_COMPLETED_EVENT, handler);
  });
});
