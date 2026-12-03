/**
 * src/components/chat/ChatBlockedModal.tsx
 *
 * O aviso que toma o lugar da conversa quando a conta está bloqueada: diz
 * porquê e até que horas (services/moderation/strikes.py).
 *
 * Aparece em qualquer sítio que abra uma conversa — um step do roadmap, um
 * exercício do Practice, o free talk, um Progress Check ou um exame de nível —,
 * porque o bloqueio é da conta e fecha as cinco.
 *
 * Nas duas avaliações diz mais uma coisa, e é a que custa: uma tentativa já
 * começada fica por acabar e conta para o período de espera (sete dias no exame,
 * dois no Progress Check). Sem esta linha o aluno fecha o aviso a pensar que só
 * perdeu uma hora, e descobre o resto no cartão, mais tarde.
 */
import React from "react";
import { AlertModal } from "../common/AlertModal";
import { blockEndTime } from "../../hooks/chat/useExitModal";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import type { ActivityKind } from "../../lib/activityLock";

// Dias de espera de cada avaliação, para a linha da tentativa perdida. As
// constantes do servidor são PROGRESS_CHECK_COOLDOWN_DAYS (selectors/
// progress_check/progress_check.py) e os sete dias de services/exam/exam.py.
const COOLDOWN_DAYS: Partial<Record<ActivityKind, number>> = {
  level_exam: 7,
  progress_check: 2,
};

/** Props do `ChatBlockedModal`. */
interface ChatBlockedModalProps {
  /** Modal visível. */
  isOpen: boolean;
  /** Instante em que o bloqueio acaba, em ISO; null usa uma hora a partir de agora. */
  blockedUntil: string | null;
  /** Fecha o aviso. */
  onClose: () => void;
  /** A actividade que ficou barrada; nas avaliações acrescenta a linha da espera. */
  activity?: ActivityKind | null;
}

/** Desenha o aviso com a hora a que o bloqueio acaba. */
export const ChatBlockedModal: React.FC<ChatBlockedModalProps> = ({
  isOpen,
  blockedUntil,
  onClose,
  activity = null,
}) => {
  const { t, lang } = useTranslation();
  const dias = activity ? COOLDOWN_DAYS[activity] : undefined;
  const corpo = t("chatBlockedBody").replace("{time}", blockEndTime(blockedUntil, lang));
  const body = dias
    ? `${corpo} ${t("chatBlockedAssessmentNote").replace("{days}", String(dias))}`
    : corpo;
  return (
    <AlertModal
      isOpen={isOpen}
      onClose={onClose}
      title={t("conversationBlockedModalTitle")}
      body={body}
      labelledBy="chat-blocked-title"
    />
  );
};
