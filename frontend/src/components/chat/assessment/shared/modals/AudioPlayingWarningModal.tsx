/**
 * src/components/chat/assessment/shared/modals/AudioPlayingWarningModal.tsx
 *
 * Aviso de áudio a tocar antes de mudar de exercício, terminar o módulo ou
 * trocar de leitor, no exame e no Progress Check. A reprodução em curso já
 * conta como gasta.
 */
import React from "react";
import { Modal } from "../../../../common/Modal";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";

/** O que o aviso precisa para se desenhar. */
interface AudioPlayingWarningModalProps {
  /** O aviso está à vista. */
  isOpen: boolean;
  /** "navigation" ao mudar de exercício ou terminar; "switch_player" ao trocar de leitor. */
  kind: "navigation" | "switch_player" | undefined;
  /** Executa a acção pendente. */
  onContinue: () => void;
  /** Cancela a acção pendente. */
  onStay: () => void;
}

/**
 * O `kind` só escolhe o texto do corpo; tudo o resto é igual nos dois casos.
 * O modal não tem `onClose`, por isso nem o clique fora nem o Escape o
 * fecham: a acção pendente tem de ser confirmada ou cancelada pelos botões.
 */
export const AudioPlayingWarningModal: React.FC<AudioPlayingWarningModalProps> = ({
  isOpen,
  kind,
  onContinue,
  onStay,
}) => {
  const { t } = useTranslation();
  return (
    <Modal
      isOpen={isOpen}
      labelledBy="audio-nav-warning-title"
    >
      <div className="centered-block-md">
        <div className="warning-icon-wrap">
          <span className="text-2xl">🔊</span>
        </div>
        <h2
          id="audio-nav-warning-title"
          className="section-title"
        >
          {t("audioStillPlaying")}
        </h2>
        <p className="text-white/80 text-base leading-relaxed max-w-sm">
          {kind === "switch_player"
            ? t("switchPlayerWarning")
            : t("navAudioWarning")}
        </p>
        <div className="flex flex-col w-full gap-3 mt-2">
          <button
            onClick={onContinue}
            className="w-full py-4 bg-amber-800 hover:bg-amber-400 text-white font-black rounded-2xl uppercase text-xs tracking-widest active:scale-95 transition-all"
          >
            {t("continueAnyway")}
          </button>
          <button
            onClick={onStay}
            className="w-full py-4 bg-white/5 border border-white/40 text-white/80 hover:text-white font-bold rounded-2xl uppercase text-xs tracking-widest transition-all"
          >
            {t("stayHere")}
          </button>
        </div>
      </div>
    </Modal>
  );
};
