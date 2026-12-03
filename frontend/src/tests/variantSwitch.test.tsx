/**
 * src/tests/variantSwitch.test.tsx
 *
 * A troca de variante confere cada pedido (hooks/dashboard/sidebar/
 * useVariantSwitch.ts): com uma falha o modal volta ao passo em que
 * estava, com o aviso, e a variante activa não muda; tentar de novo não repete a
 * criação da variante que já correu bem.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, render } from "@testing-library/react";
import React from "react";

/** Pedidos autenticados, programados em cada teste. */
const mockFetch = vi.fn();
vi.mock("../hooks/auth/useAuthFetch", () => ({
  useAuthFetch: () => mockFetch,
}));

/** Resposta com o estado dado e corpo vazio. */
const reply = (status = 200) => Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve({}) });

/** O que o hook da troca de variante devolve. */
type Hook = ReturnType<typeof import("../hooks/dashboard/sidebar/useVariantSwitch").useVariantSwitch>;

/** Monta o hook com uma conta UK já iniciada e uma US por iniciar. */
async function setup(setActive: (v: "UK" | "US") => void) {
  const { useVariantSwitch } = await import("../hooks/dashboard/sidebar/useVariantSwitch");
  const state: { current: Hook | null } = { current: null };
  const Probe: React.FC = () => {
    state.current = useVariantSwitch(
      "UK",
      { UK: { initialized: true, bot_voice: "a" }, US: { initialized: false, bot_voice: "" } },
      setActive,
      () => {},
    );
    return null;
  };
  render(<Probe />);
  return state;
}

describe("troca de variante", () => {
  afterEach(() => {
    cleanup();
    mockFetch.mockReset();
  });

  it("com a mudança de variante falhada, volta ao passo da voz com o aviso", async () => {
    const setActive = vi.fn();
    mockFetch.mockImplementationOnce(() => reply(200)).mockImplementationOnce(() => reply(500));
    const state = await setup(setActive);
    act(() => state.current?.handleVariantClick("US"));
    expect(state.current?.modalStep).toBe("voice");
    await act(async () => {
      await state.current?.applySwitch("en_US-voice");
    });
    expect(state.current?.modalStep).toBe("voice");
    expect(state.current?.switchFailed).toBe(true);
    expect(setActive.mock.calls.length).toBe(0);

    // Tentar de novo: só o PATCH, a variante já foi criada.
    mockFetch.mockImplementationOnce(() => reply(200));
    await act(async () => {
      await state.current?.applySwitch("en_US-voice");
    });
    expect(mockFetch.mock.calls.length).toBe(3);
    expect(mockFetch.mock.calls[2][0]).toBe("/api/auth/me/");
    expect(state.current?.switchFailed).toBe(false);
  });
});
