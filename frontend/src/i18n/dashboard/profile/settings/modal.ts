/**
 * src/i18n/dashboard/profile/settings/modal.ts
 *
 * Título do modal de definições do perfil.
 */
import type { SupportedLanguage } from "../../../language";

/** Uma única chave: o título "Definições" do cabeçalho do modal. */
export const settingsModalTranslations: Record<string, Record<SupportedLanguage, string>> = {
  settings: {
    "en-GB": "Settings",
    "en-US": "Settings",
    "pt-PT": "Definições",
    "pt-BR": "Configurações",
    es: "Configuración",
  },
};
