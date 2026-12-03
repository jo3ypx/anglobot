/**
 * src/tests/sessionSurvival.test.tsx
 *
 * A regra da sessão: só o botão de sair a termina.
 *
 * Uma renovação sem resposta utilizável — rede em baixo, 500, corpo ilegível —
 * insiste e deixa a sessão intacta.
 *
 * Um 401 é repetido **uma vez**, e só a segunda recusa dá a sessão por
 * acabada. A razão é a rotação de tokens: com `ROTATE_REFRESH_TOKENS` e
 * `BLACKLIST_AFTER_ROTATION` ligados, dois separadores a renovar ao mesmo
 * tempo fazem o segundo chegar com o token que o primeiro acabou de rodar, e
 * esse leva 401 — mas o cookie no browser já é o novo, e a tentativa
 * seguinte passa.
 *
 * É isto que faz um recarregamento da página nunca expulsar ninguém.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { renderHook, act, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";

/** Envolve o hook no provider, como a aplicação faz. */
async function wrapper() {
  const { AuthProvider } = await import("../context/AuthContext");
  return ({ children }: { children: ReactNode }) => (
    <AuthProvider>{children}</AuthProvider>
  );
}

/** Resposta de renovação bem sucedida, com um access token legível. */
function respostaBoa(access = "a.b.c") {
  return new Response(JSON.stringify({ access, user_id: 7 }), { status: 200 });
}

describe("a sessão perante uma renovação sem resposta", () => {
  beforeEach(() => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    sessionStorage.setItem("marca", "fica");
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
    sessionStorage.clear();
  });

  it("insiste com a rede em baixo e não apaga o que está guardado", async () => {
    // Falha sem resposta nas duas primeiras, e só depois responde.
    const fetchMock = vi
      .spyOn(global, "fetch")
      .mockRejectedValueOnce(new TypeError("Failed to fetch"))
      .mockRejectedValueOnce(new TypeError("Failed to fetch"))
      .mockResolvedValue(respostaBoa());

    const { useAuth } = await import("../hooks/auth/useAuth");
    const { result } = renderHook(() => useAuth(), { wrapper: await wrapper() });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(10_000);
    });

    await waitFor(() => expect(result.current.accessToken).toBe("a.b.c"));
    expect(result.current.sessionExpired).toBe(false);
    expect(sessionStorage.getItem("marca")).toBe("fica");
    expect(fetchMock.mock.calls.length).toBeGreaterThan(1);
  });

  it("um 500 repetido não termina a sessão", async () => {
    vi.spyOn(global, "fetch").mockResolvedValue(
      new Response("erro", { status: 500 }),
    );

    const { useAuth } = await import("../hooks/auth/useAuth");
    const { result } = renderHook(() => useAuth(), { wrapper: await wrapper() });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(30_000);
    });

    expect(result.current.sessionExpired).toBe(false);
    expect(sessionStorage.getItem("marca")).toBe("fica");
  });

  it("um corpo ilegível não termina a sessão", async () => {
    vi.spyOn(global, "fetch").mockResolvedValue(
      new Response("isto não é json", { status: 200 }),
    );

    const { useAuth } = await import("../hooks/auth/useAuth");
    const { result } = renderHook(() => useAuth(), { wrapper: await wrapper() });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(30_000);
    });

    expect(result.current.sessionExpired).toBe(false);
    expect(sessionStorage.getItem("marca")).toBe("fica");
  });
});

describe("a sessão perante uma recusa do servidor", () => {
  beforeEach(() => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    sessionStorage.setItem("marca", "fica");
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
    sessionStorage.clear();
  });

  it("um 401 é repetido uma vez, e não mais", async () => {
    const fetchMock = vi
      .spyOn(global, "fetch")
      .mockResolvedValue(new Response("{}", { status: 401 }));

    const { useAuth } = await import("../hooks/auth/useAuth");
    renderHook(() => useAuth(), { wrapper: await wrapper() });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(30_000);
    });

    const renovacoes = fetchMock.mock.calls.filter(([url]) =>
      String(url).includes("/api/auth/refresh/"),
    );
    // Duas e não uma: a segunda cobre a corrida da rotação. Duas e não mais:
    // repetir para lá disso é insistir com uma sessão que acabou mesmo.
    expect(renovacoes).toHaveLength(2);
  });

  it("um 401 seguido de um 200 mantém a sessão", async () => {
    // A corrida da rotação vista do lado do separador que a perde: a
    // primeira renovação leva 401 com o token já rodado, e a segunda passa
    // com o cookie que o outro separador gravou.
    vi.spyOn(global, "fetch")
      .mockResolvedValueOnce(new Response("{}", { status: 401 }))
      .mockResolvedValue(respostaBoa());

    const { useAuth } = await import("../hooks/auth/useAuth");
    const { result } = renderHook(() => useAuth(), { wrapper: await wrapper() });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(30_000);
    });

    await waitFor(() => expect(result.current.accessToken).toBe("a.b.c"));
    expect(result.current.sessionExpired).toBe(false);
    expect(sessionStorage.getItem("marca")).toBe("fica");
  });

  it("dois 401 seguidos deixam a sessão sem token", async () => {
    vi.spyOn(global, "fetch").mockResolvedValue(
      new Response("{}", { status: 401 }),
    );

    const { useAuth } = await import("../hooks/auth/useAuth");
    const { result } = renderHook(() => useAuth(), { wrapper: await wrapper() });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(30_000);
    });

    await waitFor(() => expect(result.current.isLoading).toBe(false));
    expect(result.current.accessToken).toBeNull();
  });
});
