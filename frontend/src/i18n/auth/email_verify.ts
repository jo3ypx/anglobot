/**
 * src/i18n/auth/email_verify.ts
 *
 * O ecrã que abre a partir do link de verificação do email
 * (pages/auth/EmailVerifyModal.tsx): a espera, o sucesso com dois corpos (um para
 * quem já tem sessão e outro para quem chega de fora) e as falhas de link
 * inválido ou expirado.
 */
import type { SupportedLanguage } from "../language";

/** As catorze chaves do ecrã de verificação de email. */
export const authEmailVerifyTranslations: Record<string, Record<SupportedLanguage, string>> = {
  verifyingEmail: {
    "en-GB": "Verifying...",
    "en-US": "Verifying...",
    "pt-PT": "A verificar...",
    "pt-BR": "Verificando...",
    es: "Verificando...",
  },
  verifyingEmailBody: {
    "en-GB": "Please wait while we verify your email address",
    "en-US": "Please wait while we verify your email address",
    "pt-PT": "Por favor, aguarda enquanto verificamos o teu endereço de e-mail",
    "pt-BR": "Por favor, aguarde enquanto verificamos seu endereço de e-mail",
    es: "Por favor, espera mientras verificamos tu dirección de correo electrónico",
  },
  emailVerifiedTitle: {
    "en-GB": "Email verified",
    "en-US": "Email verified",
    "pt-PT": "E-mail confirmado",
    "pt-BR": "E-mail confirmado",
    es: "Correo electrónico verificado",
  },
  emailVerifiedBodyAuth: {
    "en-GB": "Your email has been verified. You can now complete your setup",
    "en-US": "Your email has been verified. You can now complete your setup",
    "pt-PT": "O teu e-mail foi verificado. Já pode concluir a configuração",
    "pt-BR": "Seu e-mail foi confirmado. Agora você pode concluir a configuração",
    es: "Se ha verificado tu correo electrónico. Ya puedes completar la configuración",
  },
  emailVerifiedBodyGuest: {
    "en-GB": "Your email has been verified. You can now log in to AngloBot",
    "en-US": "Your email has been verified. You can now log in to AngloBot",
    "pt-PT": "O teu e-mail foi verificado. Já podes iniciar sessão no AngloBot",
    "pt-BR": "Seu e-mail foi confirmado. Agora você pode fazer login no AngloBot",
    es: "Se ha verificado tu correo electrónico. Ya puedes iniciar sesión en AngloBot",
  },
  continueSetup: {
    "en-GB": "Continue setup",
    "en-US": "Continue setup",
    "pt-PT": "Continuar a configuração",
    "pt-BR": "Continuar a configuração",
    es: "Continuar con la configuración",
  },
  linkExpiredTitle: {
    "en-GB": "Link expired",
    "en-US": "Link expired",
    "pt-PT": "O link expirou",
    "pt-BR": "O link expirou",
    es: "El enlace ha caducado",
  },
  linkExpiredBody: {
    "en-GB": "This verification link has expired. Verification links are valid for 24 hours",
    "en-US": "This verification link has expired. Verification links are valid for 24 hours",
    "pt-PT": "Este link de verificação expirou. Os links de verificação são válidos por 24 horas",
    "pt-BR": "Este link de verificação expirou. Os links de verificação são válidos por 24 horas",
    es: "Este enlace de verificación ha caducado. Los enlaces de verificación tienen una validez de 24 horas",
  },
  requestNewLink: {
    "en-GB": "Request new link",
    "en-US": "Request new link",
    "pt-PT": "Solicitar um novo link",
    "pt-BR": "Solicitar novo link",
    es: "Solicitar un nuevo enlace",
  },
  alreadyVerifiedTitle: {
    "en-GB": "Already verified",
    "en-US": "Already verified",
    "pt-PT": "Já verificado",
    "pt-BR": "Já verificado",
    es: "Ya verificado",
  },
  alreadyVerifiedBody: {
    "en-GB": "This email address has already been verified. You can log in to AngloBot",
    "en-US": "This email address has already been verified. You can log in to AngloBot",
    "pt-PT": "Este endereço de e-mail já foi verificado. Podes iniciar sessão no AngloBot",
    "pt-BR": "Este endereço de e-mail já foi verificado. Você pode fazer login no AngloBot",
    es: "Esta dirección de correo electrónico ya ha sido verificada. Puedes iniciar sesión en AngloBot",
  },
  invalidLinkTitle: {
    "en-GB": "Invalid link",
    "en-US": "Invalid link",
    "pt-PT": "Link inválido",
    "pt-BR": "Link inválido",
    es: "Enlace inválido",
  },
  invalidLinkBody: {
    "en-GB": "This verification link is invalid or has already been used",
    "en-US": "This verification link is invalid or has already been used",
    "pt-PT": "Este link de verificação não é válido ou já foi utilizado",
    "pt-BR": "Este link de verificação é inválido ou já foi utilizado",
    es: "Este enlace de verificación no es válido o ya se ha utilizado",
  },
  goToRegister: {
    "en-GB": "Go to register",
    "en-US": "Go to register",
    "pt-PT": "Ir para o registo",
    "pt-BR": "Ir para o cadastro",
    es: "Ir al registro",
  },
};
