/**
 * src/lib/tabSync.ts
 *
 * Aviso entre separadores do mesmo browser quando a sessão muda: registo
 * terminado, volta ao login, logout.
 *
 * Um separador não pode fechar outro — o browser só deixa fechar janelas que a
 * própria página abriu. O que se pode fazer é avisar, e é isso que acontece
 * aqui: quem muda a sessão publica a mudança num BroadcastChannel e os outros
 * separadores recarregam para o login. Sem isto, ficariam com o formulário de
 * registo preenchido e com dados de uma conta já terminada.
 *
 * Sem BroadcastChannel (browsers antigos), nada disto acontece e cada
 * separador continua como estava — é uma melhoria, não uma garantia.
 */

/** Nome do BroadcastChannel partilhado pelos separadores deste browser. */
const CHANNEL = "anglobot_auth";

/** Mudança de sessão anunciada aos outros separadores. */
export type AuthChange = "logged-out" | "back-to-login" | "registered";

/**
 * Abre o canal, ou devolve null onde o BroadcastChannel não existe ou o
 * construtor falha. Quem chama trata o null como "não avisa ninguém".
 */
function channel(): BroadcastChannel | null {
  try {
    return typeof BroadcastChannel === "undefined" ? null : new BroadcastChannel(CHANNEL);
  } catch {
    return null;
  }
}

/**
 * Avisa os outros separadores de que a sessão mudou aqui.
 *
 * Só avisa: quem trata do próprio separador é quem chama.
 */
export function announceAuthChange(change: AuthChange): void {
  const bus = channel();
  if (!bus) return;
  try {
    bus.postMessage(change);
  } finally {
    bus.close();
  }
}

/**
 * Fica à escuta das mudanças de sessão dos outros separadores.
 *
 * @param onChange O que fazer quando outro separador muda a sessão.
 * @returns Função que desliga a escuta.
 */
export function listenToAuthChanges(onChange: (change: AuthChange) => void): () => void {
  const bus = channel();
  if (!bus) return () => {};
  const handler = (event: MessageEvent) => onChange(event.data as AuthChange);
  bus.addEventListener("message", handler);
  return () => {
    bus.removeEventListener("message", handler);
    bus.close();
  };
}

/**
 * Sai deste separador para o login, com recarregamento completo, e avisa os
 * outros.
 *
 * O recarregamento é o ponto: uma navegação do React Router deixava montado o
 * formulário de registo com o email, as passwords e o token do captcha lá
 * dentro.
 */
export function leaveToLogin(change: AuthChange = "back-to-login"): void {
  announceAuthChange(change);
  window.location.replace("/login");
}
