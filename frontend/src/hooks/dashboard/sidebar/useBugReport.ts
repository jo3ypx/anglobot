/**
 * src/hooks/dashboard/sidebar/useBugReport.ts
 *
 * Formulário de reporte de erro do Sidebar, disponível em qualquer página do
 * dashboard. O contexto técnico (rota actual, User-Agent) vai no payload
 * automaticamente; o utilizador só escreve a descrição.
 */

import { useState } from "react";
import { useLocation } from "react-router-dom";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { useTranslation } from "../../i18n/useTranslation";

/** Estado e acções do modal de reportar um problema. */
export interface UseBugReportReturn {
  /** true com o modal aberto. */
  showBugReportModal: boolean;
  /** Abre o modal. */
  openBugReportModal: () => void;
  /** Fecha o modal e limpa a descrição e o resultado do envio anterior. */
  closeBugReportModal: () => void;
  /** Texto escrito pelo utilizador. */
  bugDescription: string;
  /** Escreve na descrição. */
  setBugDescription: (value: string) => void;
  /** true enquanto o envio está em curso. */
  bugReportSending: boolean;
  /** true depois de um envio bem sucedido; o modal mostra o agradecimento. */
  bugReportSent: boolean;
  /** Mensagem de erro do último envio, já traduzida; null quando não há. */
  bugReportError: string | null;
  /** Envia a descrição, com a rota actual e o User-Agent. */
  handleSubmitBugReport: () => Promise<void>;
}

/** Guarda o estado do modal e do envio. */
export function useBugReport(): UseBugReportReturn {
  const authFetch = useAuthFetch();
  const location = useLocation();
  const { t } = useTranslation();

  const [showBugReportModal, setShowBugReportModal] = useState(false);
  const [bugDescription, setBugDescription] = useState("");
  const [bugReportSending, setBugReportSending] = useState(false);
  const [bugReportSent, setBugReportSent] = useState(false);
  const [bugReportError, setBugReportError] = useState<string | null>(null);

  const openBugReportModal = () => setShowBugReportModal(true);

  const closeBugReportModal = () => {
    setShowBugReportModal(false);
    setBugDescription("");
    setBugReportSent(false);
    setBugReportError(null);
  };

  const handleSubmitBugReport = async () => {
    if (!bugDescription.trim() || bugReportSending) return;
    setBugReportSending(true);
    setBugReportError(null);
    try {
      const res = await authFetch("/api/support/report-bug/", {
        method: "POST",
        json: {
          description: bugDescription.trim(),
          page: location.pathname,
        },
      });
      if (!res.ok) throw new Error();
      setBugReportSent(true);
      // A confirmação fica visível até ao clique explícito no botão (ver
      // BugReportModal.tsx, ramo bugReportSent).
    } catch {
      setBugReportError(t("networkError"));
    } finally {
      setBugReportSending(false);
    }
  };

  return {
    showBugReportModal,
    openBugReportModal,
    closeBugReportModal,
    bugDescription,
    setBugDescription,
    bugReportSending,
    bugReportSent,
    bugReportError,
    handleSubmitBugReport,
  };
}
