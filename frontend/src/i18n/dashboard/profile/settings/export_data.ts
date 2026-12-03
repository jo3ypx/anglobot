/**
 * src/i18n/dashboard/profile/settings/export_data.ts
 *
 * Secção "Exportar dados" das definições do perfil.
 */
import type { SupportedLanguage } from "../../../language";

/** Textos da secção de exportar os dados, nas definições do perfil. */
export const settingsExportDataTranslations: Record<string, Record<SupportedLanguage, string>> = {
  exportData: {
    "en-GB": "Export my data",
    "en-US": "Export my data",
    "pt-PT": "Exportar os meus dados",
    "pt-BR": "Exportar meus dados",
    es: "Exportar mis datos",
  },
  exportDataDesc: {
    "en-GB": "Download a copy of all your personal data, with or without your recordings",
    "en-US": "Download a copy of all your personal data, with or without your recordings",
    "pt-PT": "Descarrega uma cópia de todos os teus dados pessoais, com ou sem as tuas gravações",
    "pt-BR": "Baixe uma cópia de todos os seus dados pessoais, com ou sem suas gravações",
    es: "Descarga una copia de todos tus datos personales, con o sin tus grabaciones",
  },
  exportDataWithRecordings: {
    "en-GB": "Download with my recordings (ZIP)",
    "en-US": "Download with my recordings (ZIP)",
    "pt-PT": "Descarregar com as minhas gravações (ZIP)",
    "pt-BR": "Baixar com minhas gravações (ZIP)",
    es: "Descargar con mis grabaciones (ZIP)",
  },
  exportDataRecordingsHint: {
    "en-GB": "The audio makes the file much larger, so it takes longer to prepare",
    "en-US": "The audio makes the file much larger, so it takes longer to prepare",
    "pt-PT": "O áudio torna o ficheiro muito maior, por isso demora mais a preparar",
    "pt-BR": "O áudio deixa o arquivo muito maior, por isso demora mais para preparar",
    es: "El audio hace el archivo mucho más grande, por eso tarda más en prepararse",
  },
  exportDataButton: {
    "en-GB": "Download my data (JSON)",
    "en-US": "Download my data (JSON)",
    "pt-PT": "Descarregar os meus dados (JSON)",
    "pt-BR": "Baixar meus dados (JSON)",
    es: "Descargar mis datos (JSON)",
  },
  exportingData: {
    "en-GB": "Preparing export...",
    "en-US": "Preparing export...",
    "pt-PT": "A preparar o ficheiro...",
    "pt-BR": "Preparando o arquivo...",
    es: "Preparando el archivo...",
  },
};
