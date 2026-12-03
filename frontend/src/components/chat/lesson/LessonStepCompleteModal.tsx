/**
 * src/components/chat/lesson/LessonStepCompleteModal.tsx
 *
 * Modal de conclusão de um step da lição (lesson_intro, vocabulary,
 * grammar_in_context, reading, listening, speaking, writing): mensagem de
 * parabéns, o relatório do step, o step seguinte (ou o aviso de que o que vem
 * a seguir está em construção) e um único botão.
 *
 * O relatório é desenhado pelo StepReport, o mesmo que a lista de lições
 * concluídas do perfil usa.
 */

import React, { useRef } from "react";
import { STEP_CONFIG } from "../../dashboard/roadmap/roadmapUtils";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { useDialogFocus } from "../../../hooks/ui/useDialogFocus";
import { agreeingKey } from "../../../lib/skillGender";
import { stepTitleKey } from "./lessonStepMeta";
import { StepReport } from "./StepReport";
import type { SummaryReport } from "../../../lib/lessonScript";

/**
 * Chave de tradução do nome do step seguinte. "progress_check" não é um step
 * de STEP_CONFIG, mas é o step que se segue ao último da unidade.
 */
function nextStepLabelKey(nextStepId: string | null): string | null {
  if (!nextStepId) return null;
  if (nextStepId === "progress_check") return "progressCheck";
  return STEP_CONFIG[nextStepId]?.labelKey ?? null;
}

/* ─── PROPS ──────────────────────────────────────────────────────────────── */

/** Props do `LessonStepCompleteModal`. */
export interface LessonStepCompleteModalProps {
  /** Com false, o componente não desenha nada. */
  isOpen: boolean;
  /** Título do step acabado de concluir, já traduzido (ex.: "Reading Practice"). */
  completedStepTitle: string;
  /**
   * Chave do nome do step (ex.: "lessonIntro"), para a frase concordar com
   * ele. Sem chave, a frase fica na forma masculina.
   */
  completedStepLabelKey?: string | null;
  /** Relatório do step, tal como o servidor o escreveu; null sem relatório. */
  report: SummaryReport | null;
  /** Texto a mostrar quando não há relatório. */
  fallback?: string;
  /** Id do step seguinte ("progress_check" incluído); null sem step seguinte. */
  nextStepId: string | null;
  /** O que vem a seguir na unidade está em construção (sem step seguinte). */
  nextUnderConstruction?: boolean;
  /** Chamado ao carregar no botão, o único fecho do modal. */
  onReturn: () => void;
  /** Texto do botão; por omissão, "Back to Roadmap" traduzido. */
  returnLabel?: string;
}

/* ─── COMPONENT ──────────────────────────────────────────────────────────── */

/**
 * Desenha os parabéns, os parágrafos do relatório e o nome do step seguinte,
 * com o foco preso no diálogo enquanto ele está aberto.
 */
const LessonStepCompleteModal: React.FC<LessonStepCompleteModalProps> = ({
  isOpen,
  completedStepTitle,
  completedStepLabelKey = null,
  report,
  fallback,
  nextStepId,
  nextUnderConstruction = false,
  onReturn,
  returnLabel,
}) => {
  const { t } = useTranslation();
  // O foco entra no diálogo e fica lá; só fecha pelo botão.
  const dialogRef = useRef<HTMLDivElement>(null);
  useDialogFocus(dialogRef, isOpen);
  if (!isOpen) return null;

  const nextKey = nextUnderConstruction ? "nextUnderConstruction" : nextStepLabelKey(nextStepId);

  return (
    <div
      ref={dialogRef}
      tabIndex={-1}
      role="dialog"
      aria-modal="true"
      aria-labelledby="lesson-step-complete-title"
      className="modal-overlay z-[200] p-4 bg-black/90 animate-in fade-in duration-300"
    >
      <div className="w-full max-w-lg animate-in zoom-in duration-300">
        <div className="relative bg-[#1A1C26] border-2 border-white/15 rounded-3xl overflow-hidden shadow-2xl">
          <div className="h-1.5 w-full bg-gradient-to-r from-emerald-500 via-teal-400 to-emerald-500" />

          {/* Cabeçalho */}
          <div className="px-8 pt-8 pb-5 text-center">
            <div className="mx-auto w-14 h-14 rounded-2xl border-2 border-emerald-500/50 bg-emerald-500/10 flex items-center justify-center text-3xl mb-4">
              🎉
            </div>
            <h3
              id="lesson-step-complete-title"
              className="text-white font-black text-xl uppercase tracking-tight"
            >
              {t(stepTitleKey(report?.first_try ?? null))}
            </h3>
            <p className="text-emerald-300 text-sm font-black uppercase tracking-[0.2em] mt-2">
              {t(agreeingKey("stepCompleteSubtitle", completedStepLabelKey)).replace(
                "{step}",
                completedStepTitle,
              )}
            </p>
          </div>

          {/* Relatório */}
          <div className="px-8 pb-6">
            <StepReport report={report} fallback={fallback} />
          </div>

          {/* Step seguinte */}
          {nextKey && (
            <div className="mx-8 mb-6 px-4 py-3 rounded-2xl bg-white/[0.04] border border-white/10 flex items-center justify-between">
              <span className="text-white/80 text-xs font-black uppercase tracking-[0.2em]">
                {t("nextUpLabel")}
              </span>
              <span className="text-white font-bold text-sm">{t(nextKey)}</span>
            </div>
          )}

          {/* Botão único */}
          <div className="px-8 pb-8">
            <button
              type="button"
              onClick={onReturn}
              className="w-full py-4 bg-indigo-700 hover:bg-indigo-800 text-white font-black rounded-2xl uppercase text-xs tracking-widest active:scale-95 transition-all"
            >
              {returnLabel ?? t("backToRoadmap")}
            </button>
          </div>

          <div className="h-1 w-full bg-gradient-to-r from-emerald-500/40 via-teal-400/40 to-emerald-500/40" />
        </div>
      </div>
    </div>
  );
};

export default LessonStepCompleteModal;
