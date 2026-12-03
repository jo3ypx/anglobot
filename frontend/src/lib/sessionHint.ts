/**
 * src/lib/sessionHint.ts
 *
 * Marca em localStorage que diz se este browser já teve uma sessão iniciada.
 *
 * O refresh token vive num cookie httpOnly, que o JavaScript não lê. Esta
 * marca é a única pista síncrona sobre a existência de uma sessão, e o
 * PublicRoute usa-a para decidir se espera pela renovação antes de desenhar
 * o formulário de entrada ou se o desenha logo.
 *
 * Guarda um booleano e nada mais: nem token, nem identificador, nem endereço
 * de email.
 *
 * É escrita em cada sessão obtida com sucesso (login, 2FA, registo e
 * reposição da sessão) e apagada quando o servidor recusa a renovação. O
 * logout apaga-a com o resto, pelo
 * `clearLocalStorageKeepingAuthLanguage()` de
 * pages/auth/authLanguageStorage.ts.
 */

/** Chave da marca em localStorage. */
export const SESSION_HINT_KEY = "anglobot_had_session";

/**
 * Houve uma sessão neste browser?
 *
 * Um `true` não garante que a sessão ainda serve — o refresh token pode ter
 * caducado. Diz só que vale a pena esperar pela resposta da renovação antes
 * de decidir o que desenhar.
 *
 * Um localStorage que lance devolve `true`: sem pista, espera-se, porque o
 * erro caro é mostrar o formulário a quem já tem sessão aberta.
 */
export function hasSessionHint(): boolean {
  try {
    return window.localStorage.getItem(SESSION_HINT_KEY) === "1";
  } catch {
    return true;
  }
}

/** Escreve a marca. */
export function rememberSession(): void {
  try {
    window.localStorage.setItem(SESSION_HINT_KEY, "1");
  } catch {
    // Sem armazenamento fica sem marca, e a guarda espera.
  }
}

/**
 * Apaga a marca, sem tocar no resto do localStorage.
 *
 * Usado pela reposição da sessão ao carregar a página, que não apaga mais
 * nada nem quando falha.
 */
export function forgetSession(): void {
  try {
    window.localStorage.removeItem(SESSION_HINT_KEY);
  } catch {
    // Sem armazenamento não há nada a apagar.
  }
}
