/**
 * src/i18n/auth/resend_verification.ts
 *
 * O ecrã de reenvio do email de verificação
 * (pages/auth/ResendVerificationModal.tsx).
 */
import type { SupportedLanguage } from "../language";

/** As cinco chaves do ecrã de reenvio da verificação. */
export const authResendVerificationTranslations: Record<string, Record<SupportedLanguage, string>> = {
  resendVerificationTitle: {
    "en-GB": "Resend verification code",
    "en-US": "Resend verification code",
    "pt-PT": "Reenviar código de verificação",
    "pt-BR": "Reenviar código de verificação",
    es: "Reenviar código de verificación",
  },
  resendVerificationSubtitle: {
    "en-GB": "Enter your email to receive a new verification link",
    "en-US": "Enter your email to receive a new verification link",
    "pt-PT": "Introduz o teu e-mail para receber um novo link de verificação",
    "pt-BR": "Digite seu e-mail para receber um novo link de verificação",
    es: "Introduce tu correo electrónico para recibir un nuevo enlace de verificación",
  },
  sendVerificationLink: {
    "en-GB": "Send verification link",
    "en-US": "Send verification link",
    "pt-PT": "Enviar link de verificação",
    "pt-BR": "Enviar link de verificação",
    es: "Enviar enlace de verificación",
  },
  // Continuação da frase começada por `ifAccountExistsResend`, com o endereço
  // pelo meio. Começa por minúscula e fecha com ponto final de propósito: a
  // frase inteira é "Se existir uma conta para <endereço>, foi enviado…".
  checkInboxResendBody: {
    "en-GB": "a new verification link has been sent.",
    "en-US": "a new verification link has been sent.",
    "pt-PT": "foi enviado um novo link de verificação.",
    "pt-BR": "um novo link de verificação foi enviado.",
    es: "se ha enviado un nuevo enlace de verificación.",
  },
  // Resposta ao endereço que já está confirmado (extensão 3.b do caso de uso
  // A3). É a única resposta do pacote que revela algo sobre uma conta, e é
  // deliberada. Por isso é uma frase inteira, sem o prefixo condicional.
  emailAlreadyVerifiedTitle: {
    "en-GB": "Nothing to send",
    "en-US": "Nothing to send",
    "pt-PT": "Nada a enviar",
    "pt-BR": "Nada a enviar",
    es: "Nada que enviar",
  },
  emailAlreadyVerifiedBodyBefore: {
    "en-GB": "The address",
    "en-US": "The address",
    "pt-PT": "O endereço",
    "pt-BR": "O endereço",
    es: "La dirección",
  },
  emailAlreadyVerifiedBodyAfter: {
    "en-GB": "is already verified. You can log in with it.",
    "en-US": "is already verified. You can log in with it.",
    "pt-PT": "já está confirmado. Podes entrar com ele.",
    "pt-BR": "já está confirmado. Você pode entrar com ele.",
    es: "ya está confirmada. Puedes iniciar sesión con ella.",
  },
  yourEmailAddressPlaceholder: {
    "en-GB": "Email address",
    "en-US": "Email address",
    "pt-PT": "Endereço de e-mail",
    "pt-BR": "Endereço de e-mail",
    es: "Dirección de correo electrónico",
  },
};
