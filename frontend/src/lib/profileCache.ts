/**
 * src/lib/profileCache.ts
 *
 * Junta num só pedido os `GET /api/auth/me/` que partem ao mesmo tempo.
 *
 * O roadmap e a barra lateral são desenhados na mesma montagem da mesma
 * página e precisam ambos do perfil: o primeiro da variante activa, o segundo
 * do nome, da fotografia e da mesma variante.
 *
 * A janela é de dois segundos e destina-se a pedidos simultâneos da mesma
 * montagem; não é uma cache de sessão. Uma gravação seguida de uma releitura
 * fica sempre fora da janela e vai ao servidor. `invalidateProfile()` limpa-a
 * à mão, e os avisos de perfil, de variante e de nível
 * (hooks/dashboard/shared/useProfileSync.ts) chamam-na.
 */

/** O perfil tal como o servidor o devolve; os campos variam com quem o lê. */
export type Profile = Record<string, unknown>;

/** Quanto tempo uma resposta serve para quem chega logo a seguir, em ms. */
export const PROFILE_WINDOW_MS = 2000;

/** A última resposta e o instante em que chegou. */
let _last: { profile: Profile; at: number } | null = null;
/** O pedido em curso, para quem chegar no meio esperar por ele. */
let _inFlight: Promise<Profile | null> | null = null;

/** Deita fora o que está na janela. A chamada seguinte vai ao servidor. */
export function invalidateProfile(): void {
  _last = null;
}

/**
 * O perfil da conta, do servidor ou da janela.
 *
 * Uma resposta que não sirva não é guardada, para a tentativa seguinte voltar
 * a pedir em vez de ficar presa a uma falha.
 *
 * @param authFetch O `authFetch` de hooks/auth/useAuthFetch.ts.
 * @param force Ignora a janela e vai sempre ao servidor.
 * @returns O perfil, ou null quando o pedido não correu bem.
 */
export async function fetchProfile(
  authFetch: (path: string) => Promise<Response>,
  force = false,
): Promise<Profile | null> {
  if (!force && _last && Date.now() - _last.at < PROFILE_WINDOW_MS) {
    return _last.profile;
  }
  if (!force && _inFlight) return _inFlight;

  _inFlight = (async () => {
    try {
      const res = await authFetch("/api/auth/me/");
      if (!res.ok) return null;
      const profile = (await res.json()) as Profile;
      _last = { profile, at: Date.now() };
      return profile;
    } catch {
      return null;
    } finally {
      _inFlight = null;
    }
  })();

  return _inFlight;
}
