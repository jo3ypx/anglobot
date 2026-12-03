/**
 * src/i18n/dashboard/profile/settings/delete_account.ts
 *
 * Secção "Apagar conta" das definições do perfil.
 */
import type { SupportedLanguage } from "../../../language";

/** Textos da secção de apagar a conta, nas definições do perfil. */
export const settingsDeleteAccountTranslations: Record<string, Record<SupportedLanguage, string>> = {
  deleteAccount: {
    "en-GB": "Delete account",
    "en-US": "Delete account",
    "pt-PT": "Eliminar conta",
    "pt-BR": "Excluir conta",
    es: "Eliminar cuenta",
  },
  deleteAccountWarning: {
    "en-GB": "This permanently deletes your account and all associated data. This cannot be undone",
    "en-US": "This permanently deletes your account and all associated data. This cannot be undone",
    "pt-PT": "Esta ação elimina definitivamente a tua conta e todos os dados associados. Não é possível reverter esta ação",
    "pt-BR": "Isso exclui definitivamente sua conta e todos os dados associados. Essa ação não pode ser revertida",
    es: "Esto eliminará definitivamente tu cuenta y todos los datos asociados a ella. Esta acción no se puede revertir",
  },
  typeDeleteToConfirm: {
    "en-GB": 'Type "DELETE" to confirm',
    "en-US": 'Type "DELETE" to confirm',
    "pt-PT": 'Escreve "DELETE" para confirmar',
    "pt-BR": 'Digite "DELETE" para confirmar',
    es: 'Escribe "DELETE" para confirmar',
  },
  deleteAccountButton: {
    "en-GB": "Permanently delete account",
    "en-US": "Permanently delete account",
    "pt-PT": "Eliminar conta permanentemente",
    "pt-BR": "Excluir conta permanentemente",
    es: "Eliminar cuenta permanentemente",
  },
  deletingAccount: {
    "en-GB": "Deleting account...",
    "en-US": "Deleting account...",
    "pt-PT": "A eliminar a conta...",
    "pt-BR": "Excluindo a conta...",
    es: "Eliminando la cuenta...",
  },
  accountDeletedMessage: {
    "en-GB": "Your account has been deleted. Logging you out...",
    "en-US": "Your account has been deleted. Logging you out...",
    "pt-PT": "A tua conta foi eliminada. A terminar sessão...",
    "pt-BR": "Sua conta foi excluída. Encerrando sessão...",
    es: "Tu cuenta ha sido eliminada. Cerrando sesión...",
  },
  accountDeletedSessionEnding: {
    "en-GB": "Your account has been deleted. We're signing you out...",
    "en-US": "Your account has been deleted. We're signing you out...",
    "pt-PT": "A tua conta foi apagada. Vamos terminar a sessão...",
    "pt-BR": "Sua conta foi apagada. Vamos encerrar a sessão...",
    es: "Tu cuenta ha sido eliminada. Vamos a cerrar tu sesión...",
  },
  accountDeletionFailed: {
    "en-GB": "Could not delete your account. Please try again",
    "en-US": "Could not delete your account. Please try again",
    "pt-PT": "Não foi possível eliminar a tua conta. Por favor, tenta novamente",
    "pt-BR": "Não foi possível excluir sua conta. Por favor, tente novamente",
    es: "No se ha podido eliminar tu cuenta. Por favor, inténtalo de nuevo",
  },
};
