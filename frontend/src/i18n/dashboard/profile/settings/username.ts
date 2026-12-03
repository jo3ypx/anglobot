/**
 * src/i18n/dashboard/profile/settings/username.ts
 *
 * Secção "Nome de utilizador" das definições do perfil: rótulos, estados da
 * verificação de disponibilidade e alerta de sucesso.
 *
 * As mensagens de validação do campo (`usernameTooShort`,
 * `usernameInvalidChars`, `usernameTaken`) são as do passo de onboarding
 * (i18n/onboarding/avatar_name.ts) e o `usernameChecking` é o de
 * onboarding/layout.ts: as regras são as mesmas nos dois sítios e cada chave
 * vive num módulo só.
 */
import type { SupportedLanguage } from "../../../language";

/** Rótulos e avisos da secção do nome de utilizador, nas definições do perfil. */
export const settingsUsernameTranslations: Record<string, Record<SupportedLanguage, string>> = {
  usernameSetting: {
    "en-GB": "Change your username",
    "en-US": "Change your username",
    "pt-PT": "Alterar o teu nome de utilizador",
    "pt-BR": "Alterar o seu nome de usuário",
    es: "Cambiar tu nombre de usuario",
  },
  usernameHint: {
    "en-GB": "3 to 30 characters: letters, numbers, underscores, dots and hyphens",
    "en-US": "3 to 30 characters: letters, numbers, underscores, dots and hyphens",
    "pt-PT": "3 a 30 caracteres: letras, algarismos, underscores, pontos e hífenes",
    "pt-BR": "3 a 30 caracteres: letras, números, underscores, pontos e hifens",
    es: "De 3 a 30 caracteres: letras, números, guiones bajos, puntos y guiones",
  },
  usernameFree: {
    "en-GB": "Available",
    "en-US": "Available",
    "pt-PT": "Disponível",
    "pt-BR": "Disponível",
    es: "Disponible",
  },
  usernameSaveFailed: {
    "en-GB": "Your username could not be saved. Please try again",
    "en-US": "Your username could not be saved. Please try again",
    "pt-PT": "Não foi possível guardar o teu nome de utilizador. Tenta novamente",
    "pt-BR": "Não foi possível salvar seu nome de usuário. Tente novamente",
    es: "No se ha podido guardar tu nombre de usuario. Inténtalo de nuevo",
  },
  usernameSavedModalTitle: {
    "en-GB": "Username updated",
    "en-US": "Username updated",
    "pt-PT": "Nome de utilizador atualizado",
    "pt-BR": "Nome de usuário atualizado",
    es: "Nombre de usuario actualizado",
  },
  usernameSavedModalBody: {
    "en-GB": "Your username was saved successfully",
    "en-US": "Your username was saved successfully",
    "pt-PT": "O teu nome de utilizador foi guardado com sucesso",
    "pt-BR": "Seu nome de usuário foi salvo com sucesso",
    es: "Tu nombre de usuario se ha guardado correctamente",
  },
};
