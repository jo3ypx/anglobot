/**
 * src/components/chat/assessment/placement/PlacementResultModal.tsx
 *
 * Resultado do teste de nivelamento: nível CEFR estimado e o seu nome, e o
 * botão que guarda o onboarding e segue para o roadmap. Só fecha pelo botão.
 * Se a gravação falhar, diz que não foi possível guardar e o botão passa a
 * *Tentar de novo* (hooks/onboarding/useOnboardingCompletion.ts).
 */
import React from "react";
import { Loader2 } from "lucide-react";
import { Modal } from "../../../common/Modal";
import { CEFR_LEVELS } from "../../../../types";
import { cefrLabelKey } from "../../../../lib/cefrLabels";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";

/** Props do `PlacementResultModal`. */
interface PlacementResultModalProps {
  /** Modal visível. */
  isOpen: boolean;
  /** Nível estimado (ex.: "B1"); o nome do nível só aparece para os códigos CEFR conhecidos. */
  level: string | null;
  /** true enquanto o nível está a ser guardado; desactiva o botão. */
  persisting: boolean;
  /** true depois de uma gravação falhada: aviso e *Tentar de novo*. */
  failed?: boolean;
  /** true quando a recusa foi o username estar ocupado: aviso com o motivo. */
  usernameTaken?: boolean;
  /** Chamado pelo botão de continuar. */
  onStartLearning: () => void;
}

/**
 * Mostra o nível estimado e o botão de começar. Com `failed`, acrescenta o
 * aviso e o botão passa a repetir a gravação do nível.
 */
export const PlacementResultModal: React.FC<PlacementResultModalProps> = ({
  isOpen,
  level,
  persisting,
  failed = false,
  usernameTaken = false,
  onStartLearning,
}) => {
  const { t } = useTranslation();
  /** Chave de tradução do nome do nível; vazia para códigos desconhecidos. */
  const descriptionKey =
    level && (CEFR_LEVELS as readonly string[]).includes(level) ? cefrLabelKey(level) : "";
  return (
    <Modal
      isOpen={isOpen}
      closeOnOverlayClick={false}
      labelledBy="result-modal-title"
    >
      <div className="flex flex-col items-center gap-8 text-center py-2 animate-in fade-in zoom-in duration-500">
        <div className="flex flex-col items-center gap-3">
          <div className="w-32 h-32 rounded-[2.5rem] bg-indigo-600/20 border-2 border-indigo-500/50 flex flex-col items-center justify-center shadow-[0_0_60px_rgba(99,102,241,0.2)]">
            <span className="text-5xl font-black text-white italic tracking-tighter">
              {level}
            </span>
            <span className="text-xs font-black uppercase tracking-[0.3em] text-indigo-200 mt-1">
              {descriptionKey ? t(descriptionKey) : ""}
            </span>
          </div>
        </div>
        <div>
          <h2
            id="result-modal-title"
            className="brand-heading"
          >
            {t("placementResultTitle")}
          </h2>
          <p className="text-white/80 text-base font-medium italic mt-2">
            {t("placementResultSub")}
          </p>
        </div>
        {/* O nome de utilizador ocupado é um aviso, não uma falha: o
            onboarding está feito e o botão segue para o roadmap. */}
        {usernameTaken && !persisting && (
          <p role="alert" className="text-sm font-bold text-amber-300">
            {t("onboardingUsernameTaken")}
          </p>
        )}
        {failed && !persisting && (
          <p role="alert" className="text-sm font-bold text-red-300">
            {t("onboardingSaveFailed")}
          </p>
        )}
        <button
          onClick={onStartLearning}
          disabled={persisting}
          className="w-full py-5 bg-indigo-700 hover:bg-indigo-800 disabled:opacity-50 text-white font-black rounded-2xl uppercase text-xs tracking-widest transition-all active:scale-95 shadow-xl shadow-indigo-500/10"
        >
          {persisting ? (
            <span className="flex items-center justify-center gap-3">
              <Loader2 size={16} className="animate-spin" />
              {t("settingUp")}
            </span>
          ) : failed ? (
            t("retry")
          ) : (
            t("startLearningCta")
          )}
        </button>
      </div>
    </Modal>
  );
};
