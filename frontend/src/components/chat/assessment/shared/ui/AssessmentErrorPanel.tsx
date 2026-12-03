/**
 * src/components/chat/assessment/shared/ui/AssessmentErrorPanel.tsx
 *
 * Ecrã de erro do exame e do Progress Check: mensagem opcional, data da
 * próxima tentativa (quando há período de espera) e botão para voltar ao
 * dashboard. Não há opção de repetir, porque o estado da sessão no servidor
 * depois de uma falha não é conhecido com segurança.
 */
import React from "react";
import { AlertCircle } from "lucide-react";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";

/** O que o ecrã de erro precisa para se desenhar. */
interface AssessmentErrorPanelProps {
  /** Mensagem de erro; sem mensagem, só aparece o botão. */
  message?: string | null;
  /** Data ISO 8601 da próxima tentativa possível, quando há período de espera. */
  cooldownUntil?: string | null;
  /** Texto do botão, já traduzido. */
  returnLabel: string;
  /** Chamado pelo botão. */
  onReturn: () => void;
}

/**
 * Desenha a caixa vermelha da mensagem e a linha da próxima tentativa só
 * quando as recebe; o botão aparece sempre. A data é escrita no formato local
 * do browser.
 */
export const AssessmentErrorPanel: React.FC<AssessmentErrorPanelProps> = ({
  message,
  cooldownUntil,
  returnLabel,
  onReturn,
}) => {
  const { t } = useTranslation();
  return (
    <div className="flex flex-col items-center gap-3 w-full max-w-sm mx-auto p-4 text-center">
      {message && (
        <div className="flex items-center gap-2 px-4 py-3 rounded-2xl bg-red-500/10 border border-red-500/30 text-red-200 text-sm">
          <AlertCircle size={16} className="shrink-0" />
          {message}
        </div>
      )}
      {cooldownUntil && (
        <p className="text-white/80 text-xs">
          {t("nextAvailableLabel").replace(
            "{date}",
            new Date(cooldownUntil).toLocaleString(),
          )}
        </p>
      )}
      <button
        onClick={onReturn}
        className="mt-2 px-8 py-3 rounded-full bg-indigo-700 hover:bg-indigo-800 text-white font-black text-xs uppercase tracking-widest active:scale-95 transition-all"
      >
        {returnLabel}
      </button>
    </div>
  );
};
