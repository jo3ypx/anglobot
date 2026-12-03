/**
 * src/components/chat/assessment/shared/modals/SubmitModuleModal.tsx
 *
 * Confirmação antes de submeter um módulo do exame, com o tempo que ainda
 * resta. Não fecha pelo overlay nem por Escape: só pelos botões.
 */
import React from "react";
import { Modal } from "../../../../common/Modal";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";

/** Props do `SubmitModuleModal`. */
interface SubmitModuleModalProps {
  /** Modal visível. */
  isOpen: boolean;
  /** Segundos que faltam no módulo; o aviso de tempo só aparece acima de 0. */
  timerSeconds: number;
  /** Submete o módulo. */
  onSubmit: () => void;
  /** Fecha o modal e volta aos exercícios. */
  onReview: () => void;
}

/**
 * Desenha a pergunta de confirmação, o aviso do tempo que ainda falta e os
 * dois botões: submeter e voltar aos exercícios.
 */
export const SubmitModuleModal: React.FC<SubmitModuleModalProps> = ({
  isOpen,
  timerSeconds,
  onSubmit,
  onReview,
}) => {
  const { t } = useTranslation();
  return (
    <Modal isOpen={isOpen} labelledBy="submit-modal-title">
      <div className="centered-block-md">
        <div className="warning-icon-wrap">
          <span className="text-2xl">📋</span>
        </div>
        <h2
          id="submit-modal-title"
          className="section-title"
        >
          {t("submitAnswersQuestion")}
        </h2>
        <p className="text-white/80 text-base leading-relaxed max-w-sm">
          {t("submitAnswersConfirm")}
        </p>
        {timerSeconds > 0 && (
          <p className="text-amber-200 text-base font-bold">
            {t("youStillHave")}{" "}
            <span className="text-amber-300">
              {Math.floor(timerSeconds / 60)}m {timerSeconds % 60}s
            </span>{" "}
            {t("remainingSuffix")}
          </p>
        )}
        <div className="flex flex-col w-full gap-3 mt-2">
          <button
            onClick={onSubmit}
            className="w-full py-4 bg-amber-800 hover:bg-amber-400 text-white font-black rounded-2xl uppercase text-xs tracking-widest active:scale-95 transition-all"
          >
            {t("submitAnswers")}
          </button>
          <button
            onClick={onReview}
            className="w-full py-4 bg-white/5 border border-white/40 text-white/80 hover:text-white font-bold rounded-2xl uppercase text-xs tracking-widest transition-all"
          >
            {t("reviewAnswers")}
          </button>
        </div>
      </div>
    </Modal>
  );
};
