/**
 * src/components/chat/assessment/progress_check/results/ProgressCheckResultsModal.tsx
 *
 * Resultado do Progress Check: pontuação, aprovação e pontuação por módulo
 * (progress_check_complete, services/progress_check/progress_check.py), sem
 * nível certificado nem escala Cambridge. É mais simples e informal do que o
 * ExamResultsModal, que imita um certificado, e por isso não partilha
 * subcomponentes com ele.
 *
 * O título de um resultado reprovado tem dois patamares, pela distância à nota
 * mínima (ALMOST_THERE_RATIO): "Quase lá" só perto dela.
 *
 * Os módulos saem pelos nomes de `i18n/common/skills.ts`, os mesmos do
 * roadmap e do ExamResultsModal; a chave que o servidor envia
 * (services/progress_check/progress_check.py) é em snake_case.
 */

import React from "react";
import { useNavigate } from "react-router-dom";
import { Modal } from "../../../../common/Modal";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";
import type { ProgressCheckResult } from "../../../../../hooks/chat/progress_check/progressCheckTypes";
// O marcador de "resultado pendente" só é limpo quando o aluno sai do modal
// (como no ExamResultsModal): um refresh antes disso volta a mostrar o
// resultado; depois, já não.
import { clearProgressCheckResultPending } from "../../../../../hooks/chat/assessment/assessmentSessionStorage";
import { exitFullscreenIfActive } from "../../../../../hooks/chat/assessment/assessmentUtils";

/** Chave do nome de cada módulo em `skillNameTranslations`. */
const MODULE_LABEL_KEYS: Record<string, string> = {
  listening: "listening",
  reading_use_of_english: "readingUseOfEnglish",
  writing: "writing",
  speaking: "speaking",
};

/**
 * Fracção da nota mínima a partir da qual um resultado reprovado é "Quase lá".
 * Abaixo dela o título é o do patamar de baixo: uma pontuação a menos de
 * quatro quintos da nota mínima não está perto dela.
 */
const ALMOST_THERE_RATIO = 0.8;

/** Props do `ProgressCheckResultsModal`. */
interface ProgressCheckResultsModalProps {
  /** Resultado devolvido pelo servidor no fim do Progress Check. */
  result: ProgressCheckResult;
  /** Código da unidade, usado para limpar o marcador de resultado pendente. */
  unitCode: string;
}

/**
 * Modal sempre aberto que mostra a pontuação total, se passou e a pontuação de
 * cada módulo. O único botão sai do fullscreen e volta ao roadmap.
 */
const ProgressCheckResultsModal: React.FC<ProgressCheckResultsModalProps> = ({
  result,
  unitCode,
}) => {
  const navigate = useNavigate();
  const { t } = useTranslation();

  // Sai do fullscreen, apaga o resultado pendente (um refresh deixa de
  // mostrar este modal) e volta ao dashboard. O guard do Progress Check
  // só sai do fullscreen em caso de abandono.
  const handleReturnToDashboard = async () => {
    await exitFullscreenIfActive();
    clearProgressCheckResultPending(unitCode);
    navigate("/dashboard/lessons", { replace: true });
  };

  return (
    <Modal isOpen closeOnOverlayClick={false} labelledBy="pc-result-title">
      <div className="centered-block-lg">
        <div
          className={`w-14 h-14 rounded-2xl flex items-center justify-center text-2xl border ${
            result.passed
              ? "bg-emerald-500/15 border-emerald-500/30"
              : "bg-amber-500/15 border-amber-500/30"
          }`}
        >
          {result.passed ? "✓" : "○"}
        </div>
        <div className="space-y-2">
          <h2
            id="pc-result-title"
            className="section-title"
          >
            {result.passed
              ? t("progressCheckPassed")
              : result.score >= result.threshold * ALMOST_THERE_RATIO
                ? t("almostThere")
                : t("progressCheckKeepPractising")}
          </h2>
          <p className="text-white/80 text-base leading-relaxed max-w-sm">
            {t("scoreLabel")} {result.score}% ({t("passMarkLabel")} {result.threshold}%)
          </p>
        </div>
        <div className="w-full max-w-xs space-y-1.5 text-left">
          {Object.entries(result.moduleScores).map(([mod, score]) => (
            <div key={mod} className="flex items-center justify-between text-sm">
              <span className="text-white/80">
                {MODULE_LABEL_KEYS[mod] ? t(MODULE_LABEL_KEYS[mod]) : mod.replace(/_/g, " ")}
              </span>
              <span className="text-white font-bold">
                {score !== null ? `${score}%` : "—"}
              </span>
            </div>
          ))}
        </div>
        {/* O feedback nunca é mostrado neste modal (como no ExamResultsModal):
            só a frase que indica onde o ver, no perfil. */}
        {result.feedbackAvailable && (
          <p className="text-white/80 text-xs max-w-xs">
            {t("detailedFeedbackHint")}
          </p>
        )}
        <button
          onClick={handleReturnToDashboard}
          className="w-full px-8 py-4 rounded-full bg-indigo-700 hover:bg-indigo-800 text-white font-black tracking-wide transition-all active:scale-95 text-sm uppercase italic"
        >
          {t("returnToDashboard")}
        </button>
      </div>
    </Modal>
  );
};

export default ProgressCheckResultsModal;
