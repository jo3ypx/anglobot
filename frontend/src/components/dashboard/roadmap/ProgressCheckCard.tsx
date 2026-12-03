/**
 * src/components/dashboard/roadmap/ProgressCheckCard.tsx
 *
 * Cartão do Progress Check no fim de cada unidade do roadmap: duração
 * estimada, aviso para instalar a app num browser de telemóvel (a não ser
 * com a flag `mobile_progress_check_unlocked`), período de espera entre
 * tentativas e botão para começar. Antes de começar mostra o modal "Before
 * You Begin" e verifica o microfone (o módulo de Speaking precisa dele).
 * Concluído, mostra só o estado.
 */
import React, { useState } from "react";
import { CheckCircle2, Clock, Zap } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { usePWA, canStartExam } from "../../../hooks/pwa/usePWA";
import { useFeatureFlags } from "../../../hooks/system/useFeatureFlags";
import { useAssessmentAvailability } from "../../../hooks/dashboard/roadmap/useAssessmentAvailability";
import { useMicrophoneCheck } from "../../../hooks/dashboard/roadmap/useMicrophoneCheck";
import type { StepStatus } from "./roadmapUtils";
import { formatExamDuration } from "../../../lib/examDurations";
import { getTotalProgressCheckDuration } from "../../../lib/progressCheckDurations";
import { BeforeYouBeginModal } from "./BeforeYouBeginModal";
import { MicrophoneRequiredModal } from "./MicrophoneRequiredModal";
import { InstallAppNotice, NextAttemptCountdown } from "./AssessmentCardNotices";

/** Props do `ProgressCheckCard`. */
interface ProgressCheckCardProps {
  /** Nome do cartão, já traduzido. */
  label: string;
  /** Estado do Progress Check da unidade: por abrir, actual ou concluído. */
  status: StepStatus;
  /** Nível CEFR da unidade; decide a duração estimada. */
  level: string;
  /** Código da unidade. */
  unitCode: string;
  /** Variante do inglês da conta. */
  variant: string;
  /** Chamado depois de confirmar o modal e a verificação do microfone. */
  onStart: () => void;
}

/**
 * Desenha o cartão do Progress Check da unidade, com a duração estimada.
 * Antes de começar, confirma no `BeforeYouBeginModal` e verifica o microfone;
 * fora do período disponível, mostra a contagem até à próxima tentativa.
 */
export const ProgressCheckCard: React.FC<ProgressCheckCardProps> = ({
  label,
  status,
  level,
  unitCode,
  variant,
  onStart,
}) => {
  const { t } = useTranslation();
  const { environment } = usePWA();
  const { mobile_progress_check_unlocked: mobileProgressCheckUnlocked } =
    useFeatureFlags();
  /** O Progress Check ainda não está disponível nesta unidade. */
  const locked = status === "locked";
  /** O Progress Check desta unidade já foi feito. */
  const completed = status === "completed";
  /** O modal "antes de começar" está aberto. */
  const [showWarning, setShowWarning] = useState(false);
  /** O modal do problema do microfone está aberto. */
  const [showMicError, setShowMicError] = useState(false);
  /** Soma dos minutos dos quatro módulos, escrita como "Xh Ym". */
  const estimatedDurationLabel = formatExamDuration(
    getTotalProgressCheckDuration(level),
  );

  const { available, countdown } = useAssessmentAvailability(
    locked || completed
      ? null
      : `/api/progress-check/availability/?unit_code=${encodeURIComponent(unitCode)}&variant=${variant}`,
  );
  const { micStatus, micProblem, requestMicPermission } = useMicrophoneCheck();

  const isUnavailable =
    locked ||
    available === false ||
    (!mobileProgressCheckUnlocked && !canStartExam(environment));

  return (
    <>
      <div
        className={`w-full p-1 bg-gradient-to-r from-transparent via-indigo-500/30 to-transparent ${locked ? "opacity-35" : ""}`}
      >
        <div className="bg-[#1A1C26] border border-indigo-500/30 rounded-[2.5rem] p-10 text-center relative overflow-hidden shadow-[0_20px_50px_rgba(0,0,0,0.4)]">
          <div className="flex flex-col items-center gap-4 relative z-10">
            <div
              className={`w-14 h-14 border rounded-2xl flex items-center justify-center ${
                completed
                  ? "bg-emerald-500/15 border-emerald-500/30"
                  : "bg-indigo-600/20 border-indigo-500/40"
              }`}
            >
              {completed ? (
                <CheckCircle2 size={26} className="text-emerald-300" />
              ) : (
                <Zap
                  size={26}
                  className={
                    locked ? "text-indigo-300" : "text-indigo-300 animate-pulse"
                  }
                />
              )}
            </div>
            <h4 className="section-title">
              {label}
            </h4>
            <p className="text-indigo-200/40 text-sm max-w-xs mx-auto">
              {t("validateKnowledge")}
            </p>
            {!locked && (
              <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-indigo-500/10 border border-indigo-400/30 text-indigo-300 text-xs font-black uppercase tracking-widest">
                <Clock size={14} />
                {t("estimatedDuration")}: {estimatedDurationLabel}
              </div>
            )}
            {!locked && !completed && environment === "mobile-browser" && !mobileProgressCheckUnlocked && (
              <InstallAppNotice />
            )}
            {!locked && !completed && available === false && countdown && (
              <NextAttemptCountdown countdown={countdown} />
            )}
            {completed ? (
              // Um Progress Check concluído não pode ser repetido nem revisto.
              <span className="mt-2 px-10 py-3 text-emerald-300 font-bold text-xs uppercase tracking-widest">
                {t("checkCompleted")}
              </span>
            ) : (
              <button
                disabled={isUnavailable}
                onClick={() => !isUnavailable && setShowWarning(true)}
                className="mt-2 px-10 py-3 bg-indigo-700 text-white font-bold rounded-xl text-xs uppercase tracking-widest hover:bg-indigo-700 disabled:opacity-30 disabled:cursor-not-allowed transition-colors shadow-lg shadow-indigo-600/20"
              >
                {locked ? t("completeLessonsFirst") : t("takeQuiz")}
              </button>
            )}
          </div>
        </div>
      </div>

      <BeforeYouBeginModal
        isOpen={showWarning}
        accent="indigo"
        titleId="progress-check-warning-title"
        icon={<Zap size={28} className="text-indigo-300" />}
        durationLabel={estimatedDurationLabel}
        rules={[
          t("progressCheckChecklistItem1"),
          t("examChecklistItem2"),
          t("progressCheckChecklistItem3"),
          t("progressCheckChecklistItem4"),
          t("progressCheckChecklistItem5"),
          t("assessmentChecklistRecording"),
        ]}
        startLabel={t("startProgressCheckModal")}
        checkingMicrophone={micStatus === "checking"}
        onStart={async () => {
          const micOk = await requestMicPermission();
          if (!micOk) {
            setShowMicError(true);
            return;
          }
          setShowWarning(false);
          onStart();
        }}
        onBack={() => setShowWarning(false)}
      />

      <MicrophoneRequiredModal
        isOpen={showMicError}
        onClose={() => setShowMicError(false)}
        titleId="pc-mic-error-modal-title"
        problem={micProblem ?? "denied"}
      />
    </>
  );
};
