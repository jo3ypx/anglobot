/**
 * src/components/dashboard/roadmap/FinalExamCard.tsx
 *
 * Cartão do exame de nível no fim de cada nível do roadmap: módulos,
 * duração estimada, aviso para instalar a app num browser de telemóvel (a
 * não ser com a flag `mobile_exam_unlocked`), período de espera entre
 * tentativas e botão para começar. Antes de começar mostra o modal "Before
 * You Begin" e verifica o microfone; depois navega para `/level-exam/:level`.
 */
import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, CheckCircle2, Star, Trophy } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { usePWA, canStartExam } from "../../../hooks/pwa/usePWA";
import { useFeatureFlags } from "../../../hooks/system/useFeatureFlags";
import { useAssessmentAvailability } from "../../../hooks/dashboard/roadmap/useAssessmentAvailability";
import { useMicrophoneCheck } from "../../../hooks/dashboard/roadmap/useMicrophoneCheck";
import { markIntentionalAssessmentNav } from "../../../hooks/chat/assessment/assessmentSessionStorage";
import {
  getTotalExamDuration,
  formatExamDuration,
  MODULE_ORDER,
} from "../../../lib/examDurations";
import { BeforeYouBeginModal } from "./BeforeYouBeginModal";
import { MicrophoneRequiredModal } from "./MicrophoneRequiredModal";
import { InstallAppNotice, NextAttemptCountdown } from "./AssessmentCardNotices";
import { MODULE_LABEL_KEYS } from "../../../lib/assessmentModules";

/** Props do `FinalExamCard`. */
interface FinalExamCardProps {
  /** Nível CEFR do exame. */
  level: string;
  /** Variante do inglês da conta. */
  variant: string;
  /** true enquanto o nível não está concluído. */
  locked?: boolean;
  /**
   * O exame deste nível já foi aprovado.
   *
   * O cartão fica no percurso a dizer que está concluído, como o do Progress
   * Check: quem subiu de nível continua a ver onde certificou o anterior, em
   * vez de o cartão desaparecer do percurso.
   */
  completed?: boolean;
}

/**
 * Desenha o cartão do exame do nível, com a duração estimada e os módulos.
 * Antes de começar, confirma no `BeforeYouBeginModal` e verifica o microfone;
 * fora do período disponível, mostra a contagem até à próxima tentativa.
 */
export const FinalExamCard: React.FC<FinalExamCardProps> = ({ level, variant, locked, completed }) => {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const { environment } = usePWA();
  const { mobile_exam_unlocked: mobileExamUnlocked } = useFeatureFlags();
  /** O modal "antes de começar" está aberto. */
  const [showWarning, setShowWarning] = useState(false);
  /** O modal do problema do microfone está aberto. */
  const [showMicError, setShowMicError] = useState(false);

  const { available, countdown } = useAssessmentAvailability(
    locked || completed ? null : `/api/exam/availability/?level=${level}`,
  );
  const { micStatus, micProblem, requestMicPermission } = useMicrophoneCheck();

  /** O cartão não deixa começar: nível por concluir, em espera, ou fora da app. */
  const isUnavailable =
    locked ||
    available === false ||
    (!mobileExamUnlocked && !canStartExam(environment));

  /** Soma dos minutos dos quatro módulos neste nível. */
  const estimatedMinutes = getTotalExamDuration(level);
  /** A mesma duração escrita como "Xh Ym". */
  const estimatedDurationLabel = formatExamDuration(estimatedMinutes);

  return (
    <>
      <div
        className={`w-full mt-4 p-1 bg-gradient-to-r from-transparent via-amber-500/50 to-transparent ${locked ? "opacity-35" : ""}`}
      >
        <div className="bg-[#1A1C26] border border-amber-500/50 rounded-[2.5rem] p-10 text-center shadow-[0_30px_70px_rgba(0,0,0,0.6)] relative overflow-hidden group">
          <div className="absolute -top-10 -right-10 text-amber-500/10 group-hover:text-amber-500/20 transition-all pointer-events-none">
            <Star size={220} />
          </div>
          <div className="relative z-10 flex flex-col items-center gap-5">
            <div className="w-24 h-24 bg-amber-500 rounded-[2rem] shadow-2xl flex items-center justify-center transform rotate-3 group-hover:rotate-6 transition-transform">
              <Trophy size={48} className="text-white" />
            </div>
            <div>
              <p className="text-amber-200 text-xs font-black uppercase tracking-[0.3em] mb-2">
                {t("proficiencyCertificate")}
              </p>
              <h2 className="text-4xl md:text-5xl font-black text-white uppercase italic tracking-tighter">
                {level} {t("levelExamSuffix")}
              </h2>
              <p className="text-amber-100/40 text-xs mt-2 tracking-widest uppercase font-bold">
                {t("cefrAlignedAssessment")}
              </p>
            </div>
            <p className="text-amber-100/50 text-sm max-w-sm mx-auto italic leading-relaxed">
              {t("examCardDescription")}
            </p>
            <div className="flex flex-wrap justify-center gap-2">
              {MODULE_ORDER.filter((m) => m !== "speaking").map(
                (moduleKey) => (
                  <span
                    key={moduleKey}
                    className="px-3 py-1 bg-amber-500/15 border border-amber-500/30 text-amber-300 text-xs font-black uppercase tracking-widest rounded-full"
                  >
                    {t(MODULE_LABEL_KEYS[moduleKey])}
                  </span>
                ),
              )}
              <span className="px-3 py-1 bg-pink-500/10 border border-pink-500/20 text-pink-300/70 text-xs font-black uppercase tracking-widest rounded-full">
                {t("speaking")}*
              </span>
            </div>
            <p className="text-white/80 text-xs">{t("requiresMicrophone")}</p>
            {!completed && environment === "mobile-browser" && !mobileExamUnlocked && (
              <InstallAppNotice />
            )}
            {!completed && available === false && countdown && (
              <NextAttemptCountdown countdown={countdown} />
            )}
            {completed ? (
              // Aprovado: o cartão fica no percurso como registo, e não há
              // botão — repetir um nível certificado não está previsto.
              <span className="mt-2 flex items-center gap-2 px-10 py-3 text-emerald-300 font-bold text-xs uppercase tracking-widest">
                <CheckCircle2 size={16} aria-hidden="true" />
                {t("examCompleted")}
              </span>
            ) : (
              <button
                disabled={isUnavailable}
                onClick={() => !isUnavailable && setShowWarning(true)}
                className="mt-2 px-16 py-5 bg-amber-800 rounded-2xl shadow-2xl text-white font-black uppercase tracking-[0.2em] text-sm flex items-center gap-3 hover:bg-amber-400 disabled:opacity-30 disabled:cursor-not-allowed transition-all active:scale-95"
              >
                {t("startCertification")}
                <ArrowRight size={20} />
              </button>
            )}
          </div>
        </div>
      </div>

      <BeforeYouBeginModal
        isOpen={showWarning}
        accent="amber"
        titleId="final-exam-warning-title"
        icon={<Trophy size={28} className="text-amber-300" />}
        durationLabel={estimatedDurationLabel}
        rules={[
          t("examChecklistItem1"),
          t("examChecklistItem2"),
          t("examChecklistItem3"),
          t("examChecklistItem4"),
          t("examChecklistItem5"),
          t("assessmentChecklistRecording"),
        ]}
        startLabel={t("startExamModal")}
        checkingMicrophone={micStatus === "checking"}
        onStart={async () => {
          const micOk = await requestMicPermission();
          if (!micOk) {
            setShowMicError(true);
            return;
          }
          setShowWarning(false);
          markIntentionalAssessmentNav();
          navigate(`/level-exam/${level}`, {
            state: { level, variant },
          });
        }}
        onBack={() => setShowWarning(false)}
      />

      <MicrophoneRequiredModal
        isOpen={showMicError}
        onClose={() => setShowMicError(false)}
        titleId="mic-error-modal-title"
        problem={micProblem ?? "denied"}
      />
    </>
  );
};
