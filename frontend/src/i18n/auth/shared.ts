/**
 * src/i18n/auth/shared.ts
 *
 * O que se repete entre os ecrãs de autenticação: os botões de trocar entre
 * entrar e criar conta, o "Verifica a tua caixa de correio", o voltar ao login
 * e os estados de espera.
 */
import type { SupportedLanguage } from "../language";

/** As oito chaves usadas por mais do que um ecrã de autenticação. */
export const authSharedTranslations: Record<string, Record<SupportedLanguage, string>> = {
  goToStart: {
    "en-GB": "Go to the start page",
    "en-US": "Go to the start page",
    "pt-PT": "Ir para a página inicial",
    "pt-BR": "Ir para a página inicial",
    es: "Ir a la página de inicio",
  },
  createAccount: {
    "en-GB": "Create account",
    "en-US": "Create account",
    "pt-PT": "Criar conta",
    "pt-BR": "Criar conta",
    es: "Crear cuenta",
  },
  checkYourInbox: {
    "en-GB": "Check your inbox",
    "en-US": "Check your inbox",
    "pt-PT": "Verifica a tua caixa de entrada",
    "pt-BR": "Verifique sua caixa de entrada",
    es: "Revisa tu bandeja de entrada",
  },
  backToLogin: {
    "en-GB": "Go back to login",
    "en-US": "Go back to login",
    "pt-PT": "Voltar ao início de sessão",
    "pt-BR": "Voltar ao início de sessão",
    es: "Volver al login",
  },
  ifAccountExistsResend: {
    "en-GB": "If an account exists for",
    "en-US": "If an account exists for",
    "pt-PT": "Se existir uma conta para",
    "pt-BR": "Se existir uma conta para",
    es: "Si existe una cuenta para",
  },
  loginButton: {
    "en-GB": "Log in",
    "en-US": "Log in",
    "pt-PT": "Entrar",
    "pt-BR": "Entrar",
    es: "Iniciar sesión",
  },
  connecting: {
    "en-GB": "Connecting...",
    "en-US": "Connecting...",
    "pt-PT": "A ligar...",
    "pt-BR": "Conectando...",
    es: "Conectando...",
  },
  passwordPlaceholder: {
    "en-GB": "Password",
    "en-US": "Password",
    "pt-PT": "Palavra-passe",
    "pt-BR": "Senha",
    es: "Contraseña",
  },
};
