/**
 * src/components/chat/assessment/shared/modals/AssessmentAbandonedModal.tsx
 *
 * Modal mostrado quando o guard de integridade cancela o exame de nível, o
 * Progress Check ou o placement: mudança de separador ou de janela, saída do
 * fullscreen, ou um segundo ecrã ligado a meio
 * (hooks/chat/assessment/useAssessmentGuard.ts). Só fecha pelo botão.
 *
 * O exame e o Progress Check deixam a tentativa registada no servidor, com o
 * motivo, e é isso que os textos deles dizem; o parágrafo final nomeia o
 * período de espera que daí resulta. O placement não: o abandono apaga a
 * sessão da cache e nenhum PlacementAttempt é criado, por isso tem textos
 * próprios e pode ser repetido de imediato
 * (backend: services/placement/placement_session.py).
 *
 * `manual_exit` chega aqui pelo X do cabeçalho, depois de confirmado no modal
 * de saída (hooks/chat/useExitModal.ts), e não existe no placement — esse não
 * tem X enquanto o teste decorre (components/chat/chatHeaderState.ts).
 */
import React from "react";
import { Modal } from "../../../../common/Modal";
import type { AbandonReason } from "../../../../../hooks/chat/assessment/useAssessmentGuard";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";
import { cooldownDate } from "../../../../../hooks/chat/useExitModal";

/** Props do `AssessmentAbandonedModal`. */
interface AssessmentAbandonedModalProps {
  /** Modal visível. */
  isOpen: boolean;
  /** Avaliação cancelada: exame de nível, Progress Check ou teste de nivelamento. */
  kind: "exam" | "progress_check" | "placement";
  /** Motivo detectado pelo guard; null mostra a mensagem genérica. */
  reason: AbandonReason | null;
  /**
   * Chamado pelo botão. No exame e no Progress Check sai da rota; no
   * placement recomeça o teste pela conversa da explicação, sem sair.
   */
  onReturn: () => void;
  /**
   * Data a partir da qual a avaliação pode ser repetida (`useCooldownDate`).
   * Sem ela, o parágrafo final nomeia os dias de espera em vez da data.
   */
  cooldownUntil?: Date | null;
}

/** Desenha o aviso do cancelamento, com o texto do motivo e o botão de saída. */
export const AssessmentAbandonedModal: React.FC<AssessmentAbandonedModalProps> = ({
  isOpen,
  kind,
  reason,
  onReturn,
  cooldownUntil = null,
}) => {
  const { t, lang } = useTranslation();
  /** O parágrafo do período de espera, com a data quando ela é sabida. */
  const comData = (chaveComData: string, chaveSemData: string) =>
    cooldownUntil
      ? t(chaveComData).replace("{date}", cooldownDate(cooldownUntil, lang))
      : t(chaveSemData);
  return (
    <Modal
      isOpen={isOpen}
      closeOnOverlayClick={false}
      labelledBy="abandoned-modal-title"
    >
      <div className="centered-block-lg">
        <div className="icon-badge-lg-red text-2xl">
          ⛔
        </div>
        <div className="space-y-2">
          <h2
            id="abandoned-modal-title"
            className="section-title"
          >
            {kind === "exam"
              ? t("examCancelled")
              : kind === "progress_check"
                ? t("progressCheckCancelled")
                : t("assessmentCancelled")}
          </h2>
          <p className="text-white/80 text-base leading-relaxed max-w-sm">
            {reason === "visibility_lost"
              ? kind === "progress_check"
                ? t("leftProgressCheckWindow")
                : kind === "placement"
                  ? t("leftPlacementWindow")
                  : t("leftExamWindow")
              : reason === "fullscreen_exit"
                ? kind === "placement"
                  ? t("exitedFullscreenPlacement")
                  : t("exitedFullscreen")
                : reason === "manual_exit"
                  ? kind === "progress_check"
                    ? t("leftProgressCheckByChoice")
                    : t("leftExamByChoice")
                  : t("sessionCancelled")}
          </p>
          <p className="text-white/80 text-xs mt-2">
            {kind === "exam" && comData("attemptCountsUntil", "attemptCountsWeekly")}
            {kind === "progress_check" &&
              comData("progressCheckCooldownUntil", "progressCheckCooldownNotice")}
            {kind === "placement" && t("placementAttemptNotRecorded")}
          </p>
        </div>
        <button
          onClick={onReturn}
          className="min-h-11 min-w-11 cta-btn-primary"
        >
          {kind === "placement" ? t("placementTryAgain") : t("returnToLessons")}
        </button>
      </div>
    </Modal>
  );
};
