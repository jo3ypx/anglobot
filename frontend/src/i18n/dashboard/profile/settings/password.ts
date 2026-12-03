/**
 * src/i18n/dashboard/profile/settings/password.ts
 *
 * Secção "Mudar password" das definições do perfil, e textos de password
 * partilhados com a 2FA e com "Apagar conta".
 */
import type { SupportedLanguage } from "../../../language";

/** Textos da secção de mudar a password e os de password usados noutras secções. */
export const settingsPasswordTranslations: Record<string, Record<SupportedLanguage, string>> = {
  changePasswordHint: {
    "en-GB": "Changing your password signs you out of every device, including this one",
    "en-US": "Changing your password signs you out of every device, including this one",
    "pt-PT": "Alterar a palavra-passe termina a sessão em todos os dispositivos, incluindo este",
    "pt-BR": "Alterar a senha encerra a sessão em todos os dispositivos, incluindo este",
    es: "Cambiar la contraseña cierra la sesión en todos los dispositivos, incluido este",
  },
  changePassword: {
    "en-GB": "Change password",
    "en-US": "Change password",
    "pt-PT": "Alterar palavra-passe",
    "pt-BR": "Alterar senha",
    es: "Cambiar contraseña",
  },
  currentPasswordPlaceholder: {
    "en-GB": "Current password",
    "en-US": "Current password",
    "pt-PT": "Palavra-passe atual",
    "pt-BR": "Senha atual",
    es: "Contraseña actual",
  },
  currentPasswordRequired: {
    "en-GB": "Enter your current password",
    "en-US": "Enter your current password",
    "pt-PT": "Introduz a tua palavra-passe atual",
    "pt-BR": "Digite sua senha atual",
    es: "Introduce tu contraseña actual",
  },
  currentPasswordIncorrect: {
    "en-GB": "Current password is incorrect",
    "en-US": "Current password is incorrect",
    "pt-PT": "A palavra-passe atual está incorreta",
    "pt-BR": "A senha atual está incorreta",
    es: "La contraseña actual es incorrecta",
  },
  changePasswordButton: {
    "en-GB": "Update password",
    "en-US": "Update password",
    "pt-PT": "Atualizar palavra-passe",
    "pt-BR": "Atualizar senha",
    es: "Actualizar contraseña",
  },
  changingPassword: {
    "en-GB": "Updating password...",
    "en-US": "Updating password...",
    "pt-PT": "A atualizar a palavra-passe...",
    "pt-BR": "Atualizando a senha...",
    es: "Actualizando la contraseña...",
  },
  passwordChangedRelogin: {
    "en-GB": "Password updated. Please log in again with your new password",
    "en-US": "Password updated. Please log in again with your new password",
    "pt-PT": "A palavra-passe foi atualizada. Por favor, inicia sessão novamente com a tua nova palavra-passe",
    "pt-BR": "Senha atualizada. Por favor, faça login novamente com sua nova senha",
    es: "Se ha actualizado la contraseña. Por favor, inicia sesión de nuevo con tu nueva contraseña",
  },
  passwordChangeFailed: {
    "en-GB": "Could not change your password. Please try again",
    "en-US": "Could not change your password. Please try again",
    "pt-PT": "Não foi possível alterar a tua palavra-passe. Por favor, tenta novamente",
    "pt-BR": "Não foi possível alterar sua senha. Por favor, tente novamente",
    es: "No se ha podido cambiar tu contraseña. Por favor, inténtalo de nuevo",
  },
  noPasswordSet: {
    "en-GB": "This account has no password set",
    "en-US": "This account has no password set",
    "pt-PT": "Esta conta não tem nenhuma palavra-passe definida",
    "pt-BR": "Esta conta não tem senha definida",
    es: "Esta cuenta no tiene contraseña configurada",
  },
};
