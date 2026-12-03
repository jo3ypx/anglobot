/**
 * src/i18n/dashboard/sidebar/logout.ts
 *
 * O corpo da pergunta do LogoutModal.tsx. O rótulo "Sair" e o "Cancelar" do
 * mesmo modal são `logout` e `cancel`, ambos em common/common.ts.
 */
import type { SupportedLanguage } from "../../language";

/** Uma única chave: a pergunta do modal que confirma a saída. */
export const sidebarLogoutTranslations: Record<
  string,
  Record<SupportedLanguage, string>
> = {
  logoutConfirmBody: {
    "en-GB": "Are you sure you want to log out? Your session will be completely cleared",
    "en-US": "Are you sure you want to log out? Your session will be completely cleared",
    "pt-PT": "Tens a certeza de que queres terminar a sessão? A tua sessão será totalmente eliminada",
    "pt-BR": "Tem certeza de que deseja sair? Sua sessão será totalmente encerrada",
    es: "¿Estás seguro de que quieres cerrar sesión? Tu sesión se borrará por completo",
  },
};
