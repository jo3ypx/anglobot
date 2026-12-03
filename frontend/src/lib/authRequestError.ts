/**
 * src/lib/authRequestError.ts
 *
 * Erro dos pedidos de login (`/api/token/` e `/api/auth/2fa/login-verify/`).
 * Leva o código de erro da API (lib/apiErrors.ts) em vez do texto do backend;
 * os ecrãs traduzem-no com `apiErrorKey`.
 */

/** Erro lançado quando um pedido de login não é aceite. */
export class AuthRequestError extends Error {
  /** Código de erro da API; undefined quando a resposta não trouxe código. */
  readonly code: string | undefined;

  /**
   * Sem código, a mensagem do Error fica `auth_request_failed`, para o erro
   * ter sempre um texto identificável mesmo quando a resposta veio vazia.
   */
  constructor(code: string | undefined) {
    super(code ?? "auth_request_failed");
    this.name = "AuthRequestError";
    this.code = code;
  }
}
