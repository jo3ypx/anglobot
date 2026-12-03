/**
 * src/tests/onboardingCompletion.test.tsx
 *
 * O fim do onboarding confere cada pedido (hooks/onboarding/
 * useOnboardingCompletion.ts): com uma falha não navega e fica
 * `persistFailed`; *Tentar de novo* repete só os pedidos que faltam.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, render } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import React from "react";

/** Pedidos autenticados, programados em cada teste. */
const mockFetch = vi.fn();
vi.mock("../hooks/auth/useAuthFetch", () => ({
  useAuthFetch: () => mockFetch,
}));

/** Resposta com o estado dado e corpo vazio. */
const reply = (status = 200) => Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve({}) });

/** O que o teste lê do hook do fim do onboarding. */
type Hook = { persistFailed: boolean; handleStartLearning: () => Promise<void> };

/** Monta o hook dentro das rotas do placement e devolve o seu estado. */
async function setup() {
  const { useOnboardingCompletion } = await import("../hooks/onboarding/useOnboardingCompletion");
  const state: { current: Hook | null } = { current: null };
  const Probe: React.FC = () => {
    state.current = useOnboardingCompletion("B1");
    return null;
  };
  render(
    <MemoryRouter initialEntries={["/onboarding/placement"]}>
      <Routes>
        <Route path="/onboarding/placement" element={<Probe />} />
        <Route path="/dashboard/lessons" element={<p>roadmap</p>} />
      </Routes>
    </MemoryRouter>,
  );
  return state;
}

describe("fim do onboarding", () => {
  afterEach(() => {
    cleanup();
    mockFetch.mockReset();
  });

  it("com o perfil falhado não navega, e tentar de novo repete só o perfil", async () => {
    mockFetch.mockImplementationOnce(() => reply(200)).mockImplementationOnce(() => reply(500));
    const state = await setup();
    await act(async () => {
      await state.current?.handleStartLearning();
    });
    expect(state.current?.persistFailed).toBe(true);
    expect(mockFetch.mock.calls.length).toBe(2);

    mockFetch.mockImplementationOnce(() => reply(200));
    await act(async () => {
      await state.current?.handleStartLearning();
    });
    expect(mockFetch.mock.calls.length).toBe(3);
    expect(mockFetch.mock.calls[2][0]).toBe("/api/auth/me/");
  });

  it("uma falha de rede também fica no ecrã", async () => {
    mockFetch.mockImplementationOnce(() => Promise.reject(new Error("rede")));
    const state = await setup();
    await act(async () => {
      await state.current?.handleStartLearning();
    });
    expect(state.current?.persistFailed).toBe(true);
    expect(mockFetch.mock.calls[0][0]).toBe("/api/progress/init/");
  });
});
