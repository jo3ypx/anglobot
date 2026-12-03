/**
 * src/tests/nameSettings.test.tsx
 *
 * A validação do nome nas definições do perfil
 * (hooks/dashboard/profile/settings/useNameSettings.ts): o erro de cada campo
 * aparece enquanto se escreve e não só ao gravar, porque o botão está
 * desactivado enquanto um campo for inválido e uma validação feita na gravação
 * nunca chegava a correr.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { act, renderHook } from "@testing-library/react";
import React from "react";
import {
  CHECK_DELAY,
  useNameSettings,
} from "../hooks/dashboard/profile/settings/useNameSettings";
import type { UserProfile } from "../hooks/dashboard/profile/profileTypes";
import { AuthContext } from "../context/authContextObject";
import type { AuthContextType } from "../context/AuthContext";

/** O perfil de partida: um nome válido já gravado. */
const perfil = { first_name: "Ana", last_name: "Silva" } as UserProfile;

/**
 * Contexto de autenticação mínimo: o `useAuthFetch` só lê o token e a
 * renovação, e o `useAuth` lança fora de um provider.
 */
const sessao = {
  accessToken: "token-de-teste",
  refreshAccessToken: async () => "token-de-teste",
} as unknown as AuthContextType;

/** Envolve o hook no contexto de autenticação. */
const comSessao = ({ children }: { children: React.ReactNode }) =>
  React.createElement(AuthContext.Provider, { value: sessao }, children);

/** Monta o hook com o perfil acima e um `setProfile` que não faz nada. */
function montar() {
  return renderHook(() => useNameSettings(perfil, () => {}), { wrapper: comSessao });
}

/**
 * Avança o tempo além da espera da validação.
 *
 * A espera vem do próprio módulo, e não escrita aqui: o valor subiu uma vez e o
 * teste, com o número repetido, passou a medir a espera antiga e a falhar sem
 * que nada no ecrã estivesse errado.
 */
async function passarAEspera() {
  await act(async () => {
    vi.advanceTimersByTime(CHECK_DELAY + 100);
  });
}

describe("validação do nome nas definições", () => {
  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("um nome demasiado curto acende o erro do campo sem se gravar nada", async () => {
    vi.useFakeTimers();
    const { result } = montar();

    act(() => result.current.setEditFirstName("A"));
    expect(result.current.nameFieldErrors.firstName).toBeUndefined();

    await passarAEspera();
    expect(result.current.nameFieldErrors.firstName).toBeTruthy();
    expect(result.current.canSaveName).toBe(false);
  });

  it("o erro sai assim que a tecla seguinte o corrige", async () => {
    vi.useFakeTimers();
    const { result } = montar();

    act(() => result.current.setEditFirstName("A"));
    await passarAEspera();
    expect(result.current.nameFieldErrors.firstName).toBeTruthy();

    act(() => result.current.setEditFirstName("An"));
    expect(result.current.nameFieldErrors.firstName).toBeUndefined();

    await passarAEspera();
    expect(result.current.nameFieldErrors.firstName).toBeUndefined();
    expect(result.current.canSaveName).toBe(true);
  });

  it("um nome com caracteres inválidos acende o erro", async () => {
    vi.useFakeTimers();
    const { result } = montar();

    act(() => result.current.setEditFirstName("Ana1"));
    await passarAEspera();
    expect(result.current.nameFieldErrors.firstName).toBeTruthy();
  });

  it("o apelido em branco é válido e não acende erro nenhum", async () => {
    vi.useFakeTimers();
    const { result } = montar();

    act(() => result.current.setEditLastName(""));
    await passarAEspera();
    expect(result.current.nameFieldErrors.lastName).toBeUndefined();
    expect(result.current.canSaveName).toBe(true);
  });

  it("com um campo inválido, gravar não chega a pedir nada ao servidor", async () => {
    vi.useFakeTimers();
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    const { result } = montar();

    act(() => result.current.setEditFirstName("A"));
    await passarAEspera();
    await act(async () => {
      await result.current.handleSaveName();
    });

    expect(fetchSpy).not.toHaveBeenCalled();
    expect(result.current.isSavingName).toBe(false);
  });
});
