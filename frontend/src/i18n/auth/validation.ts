/**
 * src/i18n/auth/validation.ts
 *
 * Mensagens de validação e de erro dos formulários de autenticação (login,
 * registo, recuperação de password, reenvio da verificação).
 */
import type { SupportedLanguage } from "../language";

/** Mensagens de validação e de erro dos formulários de autenticação. */
export const authValidationTranslations: Record<string, Record<SupportedLanguage, string>> = {
  emailRequired: {
    "en-GB": "Email is required",
    "en-US": "Email is required",
    "pt-PT": "É necessário indicar o endereço de e-mail",
    "pt-BR": "É necessário indicar o endereço de e-mail",
    es: "Es obligatorio introducir una dirección de correo electrónico",
  },
  emailInvalid: {
    "en-GB": "Enter a valid email address",
    "en-US": "Enter a valid email address",
    "pt-PT": "Introduz um endereço de e-mail válido",
    "pt-BR": "Digite um endereço de e-mail válido",
    es: "Introduce una dirección de correo electrónico válida",
  },
  passwordRequired: {
    "en-GB": "Password is required",
    "en-US": "Password is required",
    "pt-PT": "É necessário introduzir a palavra-passe",
    "pt-BR": "É necessário inserir a senha",
    es: "Es necesario introducir la contraseña",
  },
  confirmPasswordRequired: {
    "en-GB": "Please confirm your password",
    "en-US": "Please confirm your password",
    "pt-PT": "Por favor, confirma a tua palavra-passe",
    "pt-BR": "Por favor, confirme sua senha",
    es: "Por favor, confirma tu contraseña",
  },
  completeCaptcha: {
    "en-GB": "Please complete the CAPTCHA",
    "en-US": "Please complete the CAPTCHA",
    "pt-PT": "Por favor, completa o CAPTCHA",
    "pt-BR": "Por favor, complete o CAPTCHA",
    es: "Por favor, completa el CAPTCHA",
  },
  registrationFailed: {
    "en-GB": "Registration failed. Please try again",
    "en-US": "Registration failed. Please try again",
    "pt-PT": "O registo falhou. Por favor, tenta novamente",
    "pt-BR": "O registro falhou. Por favor, tente novamente",
    es: "El registro ha fallado. Por favor, inténtalo de nuevo",
  },
  captchaFailed: {
    "en-GB": "CAPTCHA verification failed. Please try again",
    "en-US": "CAPTCHA verification failed. Please try again",
    "pt-PT": "A verificação CAPTCHA falhou. Por favor, tenta novamente",
    "pt-BR": "Falha na verificação do CAPTCHA. Por favor, tente novamente",
    es: "La verificación CAPTCHA ha fallado. Por favor, inténtalo de nuevo",
  },
  tooManyAttempts: {
    "en-GB": "Too many attempts. Please try again later",
    "en-US": "Too many attempts. Please try again later",
    "pt-PT": "Demasiadas tentativas. Por favor, tenta novamente mais tarde",
    "pt-BR": "Excesso de tentativas. Por favor, tente novamente mais tarde",
    es: "Demasiados intentos. Por favor, inténtalo de nuevo más tarde",
  },
  loginAttemptExpired: {
    "en-GB": "This login attempt has expired. Please log in again",
    "en-US": "This login attempt has expired. Please log in again",
    "pt-PT": "Esta tentativa de início de sessão expirou. Por favor, inicia sessão novamente",
    "pt-BR": "Esta tentativa de login expirou. Por favor, faça login novamente",
    es: "Este intento de inicio de sesión ha caducado. Por favor, vuelve a iniciar sesión",
  },
  passwordTooCommon: {
    "en-GB": "This password is too common. Choose a less predictable one",
    "en-US": "This password is too common. Choose a less predictable one",
    "pt-PT": "Esta palavra-passe é demasiado comum. Escolhe uma que seja menos previsível",
    "pt-BR": "Essa senha é muito comum. Escolha uma que seja menos previsível",
    es: "Esta contraseña es demasiado común. Elige una que sea menos predecible",
  },
  passwordEntirelyNumeric: {
    "en-GB": "The password can't be made up of numbers only",
    "en-US": "The password can't be made up of numbers only",
    "pt-PT": "A palavra-passe não pode ser composta apenas por números",
    "pt-BR": "A senha não pode ser composta apenas por números",
    es: "La contraseña no puede estar compuesta únicamente por números",
  },
  passwordContextWord: {
    "en-GB": "The password must not contain words related to AngloBot",
    "en-US": "The password must not contain words related to AngloBot",
    "pt-PT": "A palavra-passe não pode conter palavras relacionadas com o AngloBot",
    "pt-BR": "A senha não pode conter palavras relacionadas ao AngloBot",
    es: "La contraseña no puede contener palabras relacionadas con AngloBot",
  },
  passwordTooLong: {
    "en-GB": "Must be 128 characters or fewer.",
    "en-US": "Must be 128 characters or fewer.",
    "pt-PT": "Não pode ter mais de 128 caracteres.",
    "pt-BR": "Não pode ter mais de 128 caracteres.",
    es: "No puede tener más de 128 caracteres.",
  },
  passwordTooSimilar: {
    "en-GB": "The password is too similar to your account details",
    "en-US": "The password is too similar to your account details",
    "pt-PT": "A palavra-passe é demasiado semelhante aos dados da tua conta",
    "pt-BR": "A senha é muito parecida com os dados da sua conta",
    es: "La contraseña se parece demasiado a los datos de tu cuenta",
  },
  tooManyCodeAttempts: {
    "en-GB": "Too many incorrect codes. Please log in again",
    "en-US": "Too many incorrect codes. Please log in again",
    "pt-PT": "Foram introduzidos demasiados códigos incorretos. Por favor, inicia sessão novamente",
    "pt-BR": "Muitos códigos incorretos. Por favor, faça login novamente",
    es: "Se han introducido demasiados códigos incorrectos. Por favor, vuelve a iniciar sesión",
  },
};
