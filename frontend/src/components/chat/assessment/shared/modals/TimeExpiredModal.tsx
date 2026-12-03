/**
 * src/components/chat/assessment/shared/modals/TimeExpiredModal.tsx
 *
 * Aviso de tempo esgotado no exame, no Progress Check ou no placement.
 * Quando aparece, a submissão automática já foi feita pelo fluxo. Só fecha
 * pelo botão.
 */
import React from "react";
import { Modal } from "../../../../common/Modal";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";

/** O que o aviso precisa para se desenhar. */
interface TimeExpiredModalProps {
  /** O aviso está à vista. */
  isOpen: boolean;
  /** Texto explicativo, já traduzido. */
  message: string;
  /** Fecha o aviso. */
  onContinue: () => void;
}

/**
 * Ícone de relógio, o título traduzido, a mensagem recebida e um só botão,
 * que chama `onContinue`. O título dá nome ao diálogo para os leitores de
 * ecrã.
 */
export const TimeExpiredModal: React.FC<TimeExpiredModalProps> = ({
  isOpen,
  message,
  onContinue,
}) => {
  const { t } = useTranslation();
  return (
    <Modal
      isOpen={isOpen}
      labelledBy="time-expired-modal-title"
    >
      <div className="centered-block-md">
        <div className="warning-icon-wrap">
          <span className="text-2xl">⏰</span>
        </div>
        <h2
          id="time-expired-modal-title"
          className="section-title"
        >
          {t("timesUp")}
        </h2>
        <p className="text-white/80 text-base leading-relaxed max-w-sm">
          {message}
        </p>
        <button
          onClick={onContinue}
          className="w-full py-4 bg-amber-800 hover:bg-amber-400 text-white font-black rounded-2xl uppercase text-xs tracking-widest active:scale-95 transition-all"
        >
          {t("continueBtn")}
        </button>
      </div>
    </Modal>
  );
};
