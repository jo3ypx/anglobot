/**
 * src/components/dashboard/profile/settings/ExportDataSection.tsx
 *
 * Secção "Exportar dados" das definições do perfil: descreve o ficheiro e
 * descarrega-o ao clicar no botão.
 *
 * Dois botões, não um com uma opção: o JSON é pequeno e imediato, e o ZIP com
 * as gravações pode ser centenas de MB. Quem só quer ver o que a app sabe de
 * si escolhe o primeiro sem ter de saber o que a opção faz.
 */
import React from "react";
import { Download, Loader2, Mic } from "lucide-react";
import { SettingsSection } from "./SettingsSection";
import { SettingsErrorRow } from "./SettingsErrorRow";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import type { UseDataExportReturn } from "../../../../hooks/dashboard/profile/settings/useDataExport";

/** O que a secção precisa para se desenhar. */
interface ExportDataSectionProps {
  /** Estado e acção vindos do hook da exportação. */
  settings: UseDataExportReturn;
}

/**
 * Secção colapsável com a descrição, a linha de erro quando existe, e o
 * botão. Durante a exportação o botão fica inactivo e troca o ícone de
 * descarga por uma roda a girar.
 */
export const ExportDataSection: React.FC<ExportDataSectionProps> = ({ settings }) => {
  const { t } = useTranslation();
  const { isExportingData, exportDataError, handleExportData } = settings;
  return (
    <SettingsSection
      icon={<Download size={16} className="text-indigo-300" />}
      title={t("exportData")}
      hint={t("exportDataDesc")}
    >
      {exportDataError && (
        <SettingsErrorRow message={exportDataError} />
      )}
      <div className="space-y-3">
        <button
          type="button"
          onClick={() => void handleExportData(false)}
          disabled={isExportingData}
          className="w-full py-4 bg-white/5 border border-white/40 text-white font-black rounded-2xl uppercase text-xs tracking-[0.2em] hover:bg-white/10 transition-all active:scale-95 disabled:opacity-40 disabled:pointer-events-none flex items-center justify-center gap-2"
        >
          {isExportingData ? (
            <>
              <Loader2 size={14} className="animate-spin" />
              {t("exportingData")}
            </>
          ) : (
            <>
              <Download size={14} />
              {t("exportDataButton")}
            </>
          )}
        </button>
        <button
          type="button"
          onClick={() => void handleExportData(true)}
          disabled={isExportingData}
          className="w-full py-4 bg-white/5 border border-white/40 text-white font-black rounded-2xl uppercase text-xs tracking-[0.2em] hover:bg-white/10 transition-all active:scale-95 disabled:opacity-40 disabled:pointer-events-none flex items-center justify-center gap-2"
        >
          <Mic size={14} />
          {t("exportDataWithRecordings")}
        </button>
        <p className="text-sm text-white/80">{t("exportDataRecordingsHint")}</p>
      </div>
    </SettingsSection>
  );
};
