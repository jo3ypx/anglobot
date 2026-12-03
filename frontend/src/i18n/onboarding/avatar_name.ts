/**
 * src/i18n/onboarding/avatar_name.ts
 *
 * Textos do passo de foto, nome e username do onboarding (AvatarName.tsx). O
 * rótulo e a dica do username estão em onboarding/layout.ts.
 */
import type { SupportedLanguage } from "../language";

/** Textos do passo de foto, nome e username do onboarding. */
export const onboardingAvatarNameTranslations: Record<string, Record<SupportedLanguage, string>> = {
  niceToMeetYou: {
    "en-GB": "Nice to meet you! I'm AngloBot :D",
    "en-US": "Nice to meet you! I'm AngloBot :D",
    "pt-PT": "Prazer em conhecer-te! Sou o AngloBot :D",
    "pt-BR": "Prazer em conhecê-lo! Sou o AngloBot :D",
    es: "¡Encantado de conocerte! Soy AngloBot :D",
  },
  letsKnowEachOther: {
    "en-GB": "Let's know each other a little better, shall we?",
    "en-US": "Let's know each other a little better, shall we?",
    "pt-PT": "Vamos conhecer-nos um pouco melhor, está bem?",
    "pt-BR": "Vamos nos conhecer um pouco melhor, que tal?",
    es: "¿Qué tal si nos conocemos un poco mejor?",
  },
  yourPhoto: {
    "en-GB": "Your photo",
    "en-US": "Your photo",
    "pt-PT": "A tua foto",
    "pt-BR": "Sua foto",
    es: "Tu foto",
  },
  photoHelps: {
    "en-GB": "A photo helps AngloBot recognise you",
    "en-US": "A photo helps AngloBot recognize you",
    "pt-PT": "Uma foto ajuda o AngloBot a reconhecer-te",
    "pt-BR": "Uma foto ajuda o AngloBot a reconhecer você",
    es: "Una foto ayuda a AngloBot a reconocerte",
  },
  avatarNotAnImage: {
    "en-GB": "This file is not a readable image. Choose a JPEG, PNG, WebP or GIF file",
    "en-US": "This file is not a readable image. Choose a JPEG, PNG, WebP or GIF file",
    "pt-PT": "Este ficheiro não é uma imagem legível. Escolhe um ficheiro JPEG, PNG, WebP ou GIF",
    "pt-BR": "Este arquivo não é uma imagem legível. Escolha um arquivo JPEG, PNG, WebP ou GIF",
    es: "Este archivo no es una imagen legible. Elige un archivo JPEG, PNG, WebP o GIF",
  },
  avatarSendFailed: {
    "en-GB": "The photo could not be sent. Check your connection and try again",
    "en-US": "The photo could not be sent. Check your connection and try again",
    "pt-PT": "Não foi possível enviar a fotografia. Verifica a tua ligação e tenta novamente",
    "pt-BR": "Não foi possível enviar a foto. Verifique sua conexão e tente novamente",
    es: "No se ha podido enviar la foto. Comprueba tu conexión e inténtalo de nuevo",
  },
  yourName: {
    "en-GB": "Your name",
    "en-US": "Your name",
    "pt-PT": "O teu nome",
    "pt-BR": "Seu nome",
    es: "Tu nombre",
  },
  firstName: {
    "en-GB": "First name",
    "en-US": "First name",
    "pt-PT": "Nome próprio",
    "pt-BR": "Primeiro nome",
    es: "Primer nombre",
  },
  lastName: {
    "en-GB": "Last name",
    "en-US": "Last name",
    "pt-PT": "Apelido",
    "pt-BR": "Sobrenome",
    es: "Apellido",
  },
  lastNameOptional: {
    "en-GB": "Last name is optional",
    "en-US": "Last name is optional",
    "pt-PT": "O apelido é opcional",
    "pt-BR": "O sobrenome é opcional",
    es: "El apellido es opcional",
  },
  optional: {
    "en-GB": "Optional",
    "en-US": "Optional",
    "pt-PT": "Opcional",
    "pt-BR": "Opcional",
    es: "Opcional",
  },
  usernameTooShort: {
    "en-GB": "At least 3 characters",
    "en-US": "At least 3 characters",
    "pt-PT": "Pelo menos 3 caracteres",
    "pt-BR": "Pelo menos 3 caracteres",
    es: "Al menos 3 caracteres",
  },
  usernameInvalidChars: {
    "en-GB": "Only letters, numbers, _ . and - are allowed",
    "en-US": "Only letters, numbers, _ . and - are allowed",
    "pt-PT": "Só são permitidas letras, números, _ . e -",
    "pt-BR": "Só são permitidas letras, números, _ . e -",
    es: "Solo se permiten letras, números, _ . y -",
  },
  usernameTaken: {
    "en-GB": "Username is already taken",
    "en-US": "Username is already taken",
    "pt-PT": "O nome de utilizador já está em uso",
    "pt-BR": "O nome de usuário já está em uso",
    es: "El nombre de usuario ya está en uso",
  },
};
