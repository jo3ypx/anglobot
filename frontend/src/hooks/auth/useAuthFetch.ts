/**
 * src/hooks/auth/useAuthFetch.ts
 *
 * Hook que devolve a função `authFetch`: `apiFetch` (lib/api.ts) com o token
 * Bearer da sessão, renovado quando falta.
 *
 * A função é sempre a mesma durante a vida do componente: lê o token e o
 * refresh do contexto por uma ref, actualizada num efeito de layout (que corre
 * antes de qualquer efeito normal do mesmo commit). Por isso pode entrar nas
 * dependências de efeitos e callbacks sem os fazer correr outra vez quando o
 * token é renovado, e nunca usa um token antigo.
 *
 * Uso:
 *   const authFetch = useAuthFetch();
 *
 *   // GET
 *   const res = await authFetch("/api/auth/me/");
 *
 *   // POST com JSON
 *   const res = await authFetch("/api/chat/", {
 *     method: "POST",
 *     json: { message, history },
 *   });
 *
 *   // POST com FormData (avatar upload)
 *   const res = await authFetch("/api/auth/me/", {
 *     method: "PATCH",
 *     body: formData,
 *   });
 */

import { useCallback, useLayoutEffect, useRef } from "react";
import { useAuth } from "@/hooks/auth/useAuth";
import { apiFetch, type ApiFetchOptions } from "@/lib/api";

// ─── TIPOS ────────────────────────────────────────────────────────────────────

/** A função devolvida pelo hook: `apiFetch` com o token da sessão já posto. */
export type AuthFetch = (path: string, options?: ApiFetchOptions) => Promise<Response>;

// ─── HOOK ─────────────────────────────────────────────────────────────────────

/**
 * Devolve uma `authFetch` de identidade estável, que a cada chamada usa o
 * token da sessão mais recente e, se ainda não houver nenhum, pede um antes do
 * pedido seguir.
 */
export function useAuthFetch(): AuthFetch {
  const { accessToken, refreshAccessToken } = useAuth();

  const sessionRef = useRef({ accessToken, refreshAccessToken });
  useLayoutEffect(() => {
    sessionRef.current = { accessToken, refreshAccessToken };
  });

  return useCallback(async (path: string, options: ApiFetchOptions = {}): Promise<Response> => {
    const session = sessionRef.current;
    // Token válido: o da sessão, ou um novo se ainda não houver.
    const token = session.accessToken ?? (await session.refreshAccessToken());
    return apiFetch(path, { ...options, token });
  }, []);
}
