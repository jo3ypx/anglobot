/**
 * src/i18n/common/password.ts
 *
 * Os campos e as regras de password, partilhados pelo registo, pela
 * recuperação e pela mudança de password no perfil (lib/passwordRules.ts
 * é o consumidor comum das regras e da força).
 */
import type { SupportedLanguage } from "../language";

/** Rótulos dos campos de password e texto das regras e da força. */
export const passwordFieldTranslations: Record<string, Record<SupportedLanguage, string>> = {
  confirmNewPasswordPlaceholder: {
    "en-GB": "Confirm new password",
    "en-US": "Confirm new password",
    "pt-PT": "Confirma a nova palavra-passe",
    "pt-BR": "Confirme a nova senha",
    es: "Confirma la nueva contraseña",
  },
  hidePassword: {
    "en-GB": "Hide password",
    "en-US": "Hide password",
    "pt-PT": "Ocultar palavra-passe",
    "pt-BR": "Ocultar senha",
    es: "Ocultar contraseña",
  },
  newPasswordPlaceholder: {
    "en-GB": "Choose new password",
    "en-US": "Choose new password",
    "pt-PT": "Escolhe uma nova palavra-passe",
    "pt-BR": "Escolha uma nova senha",
    es: "Elige una nueva contraseña",
  },
  passwordMinLength: {
    "en-GB": "Must be at least 8 characters",
    "en-US": "Must be at least 8 characters",
    "pt-PT": "Deve ter pelo menos 8 caracteres",
    "pt-BR": "Deve ter pelo menos 8 caracteres",
    es: "Debe tener al menos 8 caracteres",
  },
  passwordsDoNotMatch: {
    "en-GB": "Passwords do not match",
    "en-US": "Passwords do not match",
    "pt-PT": "As palavras-passe não coincidem",
    "pt-BR": "As senhas não coincidem",
    es: "Las contraseñas no coinciden",
  },
  passwordsMatch: {
    "en-GB": "Passwords match",
    "en-US": "Passwords match",
    "pt-PT": "As palavras-passe coincidem",
    "pt-BR": "As senhas coincidem",
    es: "Las contraseñas coinciden",
  },
  pwRuleMinLength: {
    "en-GB": "At least 8 characters",
    "en-US": "At least 8 characters",
    "pt-PT": "Pelo menos 8 caracteres",
    "pt-BR": "Pelo menos 8 caracteres",
    es: "Al menos 8 caracteres",
  },
  // As quatro palavras do ContextWordValidator (config/django/base.py). O
  // validador ignora maiusculas e acentos, por isso a palavra portuguesa vai
  // aqui com o acento que tem na lingua, e "ingles" continua recusado.
  pwRuleNoAppWords: {
    "en-GB": "No \u201cAngloBot\u201d, \u201cAnglo\u201d, \u201cEnglish\u201d or \u201cIngl\u00eas\u201d",
    "en-US": "No \u201cAngloBot\u201d, \u201cAnglo\u201d, \u201cEnglish\u201d or \u201cIngl\u00eas\u201d",
    "pt-PT": "Sem \u201cAngloBot\u201d, \u201cAnglo\u201d, \u201cEnglish\u201d nem \u201cIngl\u00eas\u201d",
    "pt-BR": "Sem \u201cAngloBot\u201d, \u201cAnglo\u201d, \u201cEnglish\u201d nem \u201cIngl\u00eas\u201d",
    es: "Sin \u201cAngloBot\u201d, \u201cAnglo\u201d, \u201cEnglish\u201d ni \u201cIngl\u00eas\u201d",
  },
  pwRuleNotOnlyDigits: {
    "en-GB": "Not only numbers",
    "en-US": "Not only numbers",
    "pt-PT": "N\u00e3o s\u00f3 algarismos",
    "pt-BR": "N\u00e3o apenas n\u00fameros",
    es: "No s\u00f3lo n\u00fameros",
  },
  pwRuleServerNote: {
    "en-GB": "Passwords that are very common, or close to your name or email, are also refused.",
    "en-US": "Passwords that are very common, or close to your name or email, are also refused.",
    "pt-PT": "S\u00e3o tamb\u00e9m recusadas palavras-passe muito comuns ou parecidas com o teu nome ou email.",
    "pt-BR": "Tamb\u00e9m s\u00e3o recusadas senhas muito comuns ou parecidas com o seu nome ou e-mail.",
    es: "Tambi\u00e9n se rechazan las contrase\u00f1as muy comunes o parecidas a tu nombre o correo.",
  },
  pwStrengthFair: {
    "en-GB": "Fair",
    "en-US": "Fair",
    "pt-PT": "Razoável",
    "pt-BR": "Razoável",
    es: "Aceptable",
  },
  pwStrengthGood: {
    "en-GB": "Good",
    "en-US": "Good",
    "pt-PT": "Boa",
    "pt-BR": "Boa",
    es: "Buena",
  },
  pwStrengthLabel: {
    "en-GB": "Strength",
    "en-US": "Strength",
    "pt-PT": "Força",
    "pt-BR": "Força",
    es: "Fuerza",
  },
  pwStrengthStrong: {
    "en-GB": "Strong",
    "en-US": "Strong",
    "pt-PT": "Forte",
    "pt-BR": "Forte",
    es: "Fuerte",
  },
  pwStrengthWeak: {
    "en-GB": "Weak",
    "en-US": "Weak",
    "pt-PT": "Fraca",
    "pt-BR": "Fraca",
    es: "Débil",
  },
  showPassword: {
    "en-GB": "Show password",
    "en-US": "Show password",
    "pt-PT": "Mostrar palavra-passe",
    "pt-BR": "Mostrar senha",
    es: "Mostrar contraseña",
  },
};
