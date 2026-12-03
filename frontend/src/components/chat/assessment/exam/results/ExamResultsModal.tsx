/**
 * src/components/chat/assessment/exam/results/ExamResultsModal.tsx
 *
 * Modal de resultado final do exame de nível, com o formato de um
 * Statement of Results: nível certificado, pontuação na escala Cambridge,
 * percentagem de cada módulo e próximo passo. Os valores vêm de
 * POST /api/exam/complete/ (ver `useExamFlow`).
 *
 * Só um resultado aprovado certifica: numa reprovação a abertura diz que o
 * documento regista uma tentativa, e as linhas que nomeiam um nível
 * certificado — a do exame tentado e a do nível com a sua descrição — não são
 * desenhadas, porque a linha de cima já diz qual foi o exame.
 */

import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";
import { useAuthFetch } from "../../../../../hooks/auth/useAuthFetch";
import { clearExamResultPending } from "../../../../../hooks/chat/assessment/assessmentSessionStorage";
import type { ExamResultData } from "../../../../../hooks/chat/exam/examTypes";
import { exitFullscreenIfActive } from "../../../../../hooks/chat/assessment/assessmentUtils";
import { cefrLabelKey } from "../../../../../lib/cefrLabels";

/* ─── TYPES ──────────────────────────────────────────────────────────────────── */

/** Props do `ExamResultsModal`. */
interface ExamResultsModalProps {
  /** Resultado final do exame. */
  result: ExamResultData;
  /** Nível CEFR do exame feito. */
  level: string;
  /** Nome mostrado no resultado ("Candidate" por omissão). */
  username?: string;
}

/* ─── LINHA DE MÓDULO ────────────────────────────────────────────────────────── */

// Linha de um módulo com a sua percentagem (0–100%), ou "—" sem pontuação.
// A escala Cambridge só se aplica ao resultado global.
const ModuleRow: React.FC<{
  label: string;
  score: number | null | undefined;
}> = ({ label, score }) => (
  <div className="flex items-center justify-between py-2 border-b border-white/5 last:border-0">
    <span className="text-white/80 text-sm font-medium">{label}</span>
    <span className="text-white font-black text-sm tabular-nums">
      {score == null ? "—" : `${score.toFixed(0)}%`}
    </span>
  </div>
);

/* ─── COMPONENT ──────────────────────────────────────────────────────────────── */

/**
 * Desenha o Statement of Results e, sem o nível certificado, a data a partir
 * da qual o exame pode ser repetido.
 */
const ExamResultsModal: React.FC<ExamResultsModalProps> = ({
  result,
  level,
  username,
}) => {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const authFetch = useAuthFetch();

  // Sem o nível do exame certificado (reprovação ou nível anterior), há
  // período de espera: a data da próxima tentativa vem de
  // /api/exam/availability/, a mesma fonte do cartão do exame no dashboard.
  /** Data a partir da qual o exame pode ser repetido; null sem período de espera ou sem resposta. */
  const [nextAvailable, setNextAvailable] = useState<Date | null>(null);

  useEffect(() => {
    if (result.reachedTargetLevel) return;
    let cancelled = false;
    authFetch(`/api/exam/availability/?level=${level}`)
      .then((res) => res.json())
      .then((data) => {
        if (!cancelled && data.next_available) {
          setNextAvailable(new Date(data.next_available));
        }
      })
      .catch(() => {
        // Sem resposta, a data não é mostrada; o cartão do exame no
        // dashboard também a mostra.
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [result.reachedTargetLevel, level]);

  /** Nível certificado, que pode ser o anterior ao do exame; sem certificação, o nível do exame. */
  const displayLevel = result.certifiedLevel ?? level;
  /** true quando foi certificado um nível diferente do nível do exame. */
  const droppedLevel =
    result.certifiedLevel !== null && result.certifiedLevel !== level;
  /** Descrição do nível certificado, que com `droppedLevel` não é a do exame. */
  const certifiedDesc = t(cefrLabelKey(displayLevel));

  // Sai do fullscreen, apaga o resultado pendente (um refresh deixa de
  // mostrar este modal) e volta ao dashboard.
  const handleReturnToDashboard = async () => {
    await exitFullscreenIfActive();
    clearExamResultPending(level);
    navigate("/dashboard/lessons");
  };

  return (
    <div className="modal-overlay z-[200] p-4 bg-black/90 animate-in fade-in duration-300">
      <div className="w-full max-w-lg animate-in zoom-in duration-300">
        <div className="relative bg-[#1A1C26] border-2 border-white/15 rounded-3xl overflow-hidden shadow-2xl">
          <div className="h-1.5 w-full bg-gradient-to-r from-indigo-600 via-blue-500 to-indigo-600" />

          {/* Cabeçalho */}
          <div className="px-8 pt-7 pb-5 border-b border-white/8">
            <div className="flex items-center justify-between mb-1">
              <div>
                <p className="text-white/80 text-xs font-black uppercase tracking-[0.3em]">
                  AngloBot
                </p>
                <p className="text-white/80 text-xs uppercase tracking-[0.2em]">
                  {t("englishAssessment")}
                </p>
              </div>
              <div
                className={`w-12 h-12 rounded-2xl border-2 flex items-center justify-center font-black text-xl ${
                  result.passed
                    ? "border-emerald-500/50 bg-emerald-500/10 text-emerald-200"
                    : "border-red-500/40 bg-red-500/10 text-red-200"
                }`}
              >
                {result.passed ? "✓" : "✗"}
              </div>
            </div>
          </div>

          {/* Candidate + level certified */}
          <div className="px-8 py-6 border-b border-white/8">
            <p className="text-white/80 text-xs uppercase tracking-widest mb-1">
              {result.passed ? t("thisIsToCertify") : t("thisIsToRecord")}
            </p>
            <p className="text-white font-black text-xl uppercase tracking-tight mb-5">
              {username || t("examCandidateFallback")}
            </p>

            {result.passed ? (
              <>
                <p className="text-white/80 text-xs uppercase tracking-widest mb-1">
                  {droppedLevel
                    ? `${t("didNotReachPrefix")} ${level}, ${t("butHasBeenCertifiedSuffix")}`
                    : t("hasBeenCertifiedAt")}
                </p>
                <p className="font-black text-3xl text-emerald-300">
                  {displayLevel} — {certifiedDesc}
                </p>
              </>
            ) : (
              <>
                <p className="text-white/80 text-xs uppercase tracking-widest mb-1">
                  {t("attempted")}
                </p>
                <p className="font-black text-3xl text-red-300">
                  {level} {t("levelExamSuffix")}
                </p>
              </>
            )}

            {/* O exame tentado, e o nível certificado em grande, só depois de
                uma aprovação: numa reprovação repetiam, palavra por palavra, a
                linha de cima. O nível em grande é o certificado, que com
                `droppedLevel` não é o do exame. */}
            {result.passed && (
              <>
                <p className="text-white/80 text-xs uppercase tracking-widest mt-4 mb-1">
                  {t("examAttempted")}
                </p>
                <p className="text-white font-black text-lg">{level} {t("levelExamSuffix")}</p>
                <p className="text-white/80 text-xs mt-0.5">
                  AngloBot {t("proficiencyAssessmentCefr")}
                </p>

                <div className="mt-4 flex items-baseline gap-3">
                  <span className="text-white font-black text-4xl">{displayLevel}</span>
                  <span className="text-white/80 text-sm">{certifiedDesc}</span>
                </div>
              </>
            )}
          </div>

          {/* Scores */}
          <div className="px-8 py-5 border-b border-white/8">
            <div className="flex items-center justify-between mb-4">
              <p className="text-white/80 text-xs uppercase tracking-widest">
                {t("overallScore")}
              </p>
              <p className="text-white font-black text-2xl tabular-nums">
                {result.cambridgeScaleScore}
              </p>
            </div>
            <ModuleRow label={t("listening")} score={result.listeningScore} />
            <ModuleRow
              label={t("readingUseOfEnglish")}
              score={result.readingScore}
            />
            <ModuleRow label={t("writing")} score={result.writingScore} />
            <ModuleRow label={t("speaking")} score={result.speakingScore} />
            <p className="text-white/80 text-xs mt-3 italic">
              {t("overallScoreExplanation")} {level} {t("examWindowModuleScores")}
            </p>
          </div>

          {/* Next level / outcome */}
          {result.passed && result.reachedTargetLevel && (
            <div className="px-8 py-4 border-b border-white/8 bg-emerald-500/5">
              {result.nextLevel ? (
                <p className="text-emerald-300 text-base font-bold">
                  🎓 {t("promotedTo")}{" "}
                  <span className="font-black">{result.nextLevel}</span> —{" "}
                  {t(cefrLabelKey(result.nextLevel))}
                </p>
              ) : (
                <p className="text-amber-300 text-base font-bold">
                  🏆 {t("highestLevelAchieved")}
                </p>
              )}
            </div>
          )}

          {result.passed && droppedLevel && (
            <div className="px-8 py-4 border-b border-white/8 bg-amber-500/5">
              <p className="text-amber-200 text-base font-bold">
                {t("strongPerformancePrefix")} {displayLevel},{" "}
                {t("strongPerformanceSuffix")} {level} {t("targetSuffix")}
              </p>
            </div>
          )}

          {!result.passed && (
            <div className="px-8 py-4 border-b border-white/8 bg-red-500/5">
              <p className="text-red-200 text-base">
                {t("keepPractisingPrefix")} {level} {t("examAgainSoonSuffix")}
              </p>
            </div>
          )}

          {/* Data da próxima tentativa, quando o nível do exame não foi certificado. */}
          {!result.reachedTargetLevel && nextAvailable && (
            <div className="px-8 py-3 border-b border-white/8 bg-white/[0.02]">
              <p className="text-white/80 text-xs font-bold uppercase tracking-widest text-center">
                {t("canAttemptAgainOnPrefix")} {level} {t("againOnSuffix")}{" "}
                {nextAvailable.toLocaleDateString(undefined, {
                  day: "numeric",
                  month: "long",
                  year: "numeric",
                })}
              </p>
            </div>
          )}

          {/* Indica onde consultar o feedback escrito (histórico no perfil). */}
          {result.detailedFeedbackAvailable && (
            <div className="px-8 py-3 border-b border-white/8 bg-white/[0.02]">
              <p className="text-white/80 text-xs text-center">
                {t("detailedFeedbackHint")}
              </p>
            </div>
          )}

          {/* Footer */}
          <div className="px-8 py-5">
            <button
              onClick={handleReturnToDashboard}
              className="w-full py-4 bg-indigo-700 hover:bg-indigo-800 text-white font-black rounded-2xl uppercase text-xs tracking-widest active:scale-95 transition-all"
            >
              {t("returnToDashboard")}
            </button>
          </div>

          <div className="h-1 w-full bg-gradient-to-r from-indigo-600/40 via-blue-500/40 to-indigo-600/40" />
        </div>
      </div>
    </div>
  );
};

export default ExamResultsModal;
