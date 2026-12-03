/**
 * src/components/dashboard/sidebar/BugReportModal.tsx
 *
 * Modal de reporte de erro aberto pelo Sidebar. O estado e os handlers vivem em
 * hooks/dashboard/sidebar/useBugReport.ts e chegam aqui por prop.
 */

import React from "react";
import { AlertTriangle } from "lucide-react";
import { Modal } from "../../common/Modal";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import type { UseBugReportReturn } from "../../../hooks/dashboard/sidebar/useBugReport";

/**
 * Desenha a caixa de descrição e o botão de enviar; depois de enviado, dá
 * lugar à confirmação. Enquanto envia, não se pode fechar.
 */
export const BugReportModal: React.FC<UseBugReportReturn> = ({
  showBugReportModal,
  closeBugReportModal,
  bugDescription,
  setBugDescription,
  bugReportSending,
  bugReportSent,
  bugReportError,
  handleSubmitBugReport,
}) => {
  const { t } = useTranslation();

  return (
    <Modal
      isOpen={showBugReportModal}
      onClose={() => !bugReportSending && closeBugReportModal()}
      closeOnOverlayClick={!bugReportSending}
      labelledBy="bug-report-modal-title"
    >
      <div className="centered-block-lg">
        <div className="icon-badge-lg">
          <AlertTriangle size={26} className="text-indigo-300" />
        </div>
        <div className="space-y-2">
          <h2
            id="bug-report-modal-title"
            className="section-title"
          >
            {t("reportProblem")}
          </h2>
          <p className="text-white/80 text-sm leading-relaxed">
            {t("reportProblemBody")}
          </p>
        </div>

        {bugReportSent ? (
          <div className="flex flex-col gap-3 py-2">
            <p className="text-emerald-300 font-bold text-sm">
              {t("reportProblemSent")}
            </p>
            {/* A confirmação fica visível até ao clique explícito neste
                botão. */}
            <button
              onClick={closeBugReportModal}
              className="w-full py-4 bg-white/5 text-white font-black rounded-2xl uppercase text-xs tracking-widest hover:bg-white/10 transition-all active:scale-95"
            >
              {t("gotIt")}
            </button>
          </div>
        ) : (
          <>
            <textarea
              value={bugDescription}
              onChange={(e) => setBugDescription(e.target.value)}
              placeholder={t("reportProblemPlaceholder")}
              aria-label={t("reportProblemPlaceholder")}
              aria-invalid={!!bugReportError}
              aria-describedby={bugReportError ? "bug-report-error" : undefined}
              rows={5}
              disabled={bugReportSending}
              className="w-full bg-white/5 border border-white/40 rounded-2xl p-4 text-white text-sm placeholder:text-white/80 placeholder:italic focus:outline-none focus:border-indigo-500/50 resize-none disabled:opacity-50"
            />
            {bugReportError && (
              <p id="bug-report-error" role="alert" className="text-red-300 text-xs font-bold">
                {bugReportError}
              </p>
            )}
            <div className="flex flex-col w-full gap-3 mt-2">
              <button
                onClick={handleSubmitBugReport}
                disabled={!bugDescription.trim() || bugReportSending}
                className="w-full py-4 bg-indigo-700 hover:bg-indigo-700 text-white font-black rounded-2xl uppercase text-xs tracking-widest active:scale-95 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {bugReportSending ? t("sending") : t("send")}
              </button>
              <button
                onClick={closeBugReportModal}
                disabled={bugReportSending}
                className="w-full py-4 bg-white/5 text-white/80 font-bold rounded-2xl uppercase text-xs tracking-widest hover:bg-white/10 transition-all disabled:opacity-50"
              >
                {t("cancel")}
              </button>
            </div>
          </>
        )}
      </div>
    </Modal>
  );
};
