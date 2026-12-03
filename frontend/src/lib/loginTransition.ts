/**
 * src/lib/loginTransition.ts
 *
 * Marca, em memória, a janela entre um login bem sucedido e a navegação que se
 * lhe segue. Enquanto dura, a guarda das rotas públicas
 * (components/auth/PublicRoute.tsx) não redirecciona sozinha: quem decide para
 * onde ir é a própria página de autenticação, depois de mostrar o modal de
 * login bem-sucedido durante o tempo inteiro.
 *
 * Sem isto, os dois caminhos corriam ao mesmo tempo — a guarda pedia
 * /api/auth/me/ e navegava em algumas centenas de milissegundos, tirando o
 * modal do ecrã quase no instante em que ele aparecia.
 *
 * A marca não é persistida: vale só para o separador actual e desaparece num
 * recarregamento da página.
 */

/** Há um login à espera de que a página de autenticação navegue. */
let loginTransitionActive = false;

/** Abre a janela. Chamado assim que o login é aceite, antes do modal aparecer. */
export function beginLoginTransition(): void {
  loginTransitionActive = true;
}

/** Fecha a janela. Chamado quando a página de autenticação sai do ecrã. */
export function endLoginTransition(): void {
  loginTransitionActive = false;
}

/** A guarda das rotas públicas deve deixar a navegação à página de autenticação. */
export function isLoginTransitionActive(): boolean {
  return loginTransitionActive;
}
