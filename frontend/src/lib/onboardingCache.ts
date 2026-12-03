/**
 * src/lib/onboardingCache.ts
 *
 * O campo `onboarding_completed` do perfil, guardado no sessionStorage.
 *
 * O ProtectedRoute lê-o para decidir se deixa passar ou manda para o
 * onboarding. Escrevem-no os três sítios que sabem o que o servidor tem: o
 * próprio ProtectedRoute, o AuthHome a seguir a um login, e o
 * useOnboardingCompletion quando acaba de marcar a configuração como feita.
 *
 * Fica no sessionStorage: é por separador e desaparece quando ele fecha. O
 * `sessionStorage.clear()` do logout (context/AuthContext.tsx) apaga-o.
 *
 * Só se escreve aqui o que veio do servidor. Um pedido que falhe deixa a
 * marca como estava, para a leitura seguinte voltar a perguntar em vez de
 * usar um valor inventado.
 */

/** Chave da marca no sessionStorage. */
export const ONBOARDING_CACHE_KEY = "anglobot_onboarding_completed";

/**
 * O valor guardado, ou `null` quando ainda não há nenhum.
 *
 * O `null` distingue-se do `false`: só o segundo é uma resposta do servidor,
 * e só ele manda alguém para o onboarding. Um sessionStorage que lance (modo
 * privado com armazenamento bloqueado) devolve `null`.
 */
export function readOnboardingCompleted(): boolean | null {
  try {
    const raw = sessionStorage.getItem(ONBOARDING_CACHE_KEY);
    return raw === null ? null : raw === "true";
  } catch {
    return null;
  }
}

/**
 * Guarda o valor que o servidor respondeu.
 *
 * @param completed O campo `onboarding_completed` do GET /api/auth/me/.
 */
export function writeOnboardingCompleted(completed: boolean): void {
  try {
    sessionStorage.setItem(ONBOARDING_CACHE_KEY, String(completed));
  } catch {
    // Sem armazenamento fica sem marca, e a leitura seguinte pergunta.
  }
}
