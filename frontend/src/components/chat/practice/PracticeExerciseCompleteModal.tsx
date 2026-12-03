/**
 * src/components/chat/practice/PracticeExerciseCompleteModal.tsx
 *
 * Modal de conclusão de um exercício do banco do Practice: aparece depois de o
 * bot fechar o exercício com o feedback, mostra o que o aluno acertou à
 * primeira e devolve-o à página do skill por um único botão.
 *
 * É o fim do exercício e o fim da aula. Um cartão do Practice abre um
 * exercício e termina nele — não há "próximo exercício" para onde ir, e é por
 * isso que este modal tem um botão só, ao contrário do da lição, que anuncia o
 * step seguinte.
 *
 * Gémeo do LessonStepCompleteModal e não uma reutilização dele: aquele fala de
 * steps, do nome do step em concordância e do que vem a seguir na unidade, e
 * nada disso existe aqui. O desenho é o mesmo de propósito, para o aluno
 * reconhecer o fim de uma coisa nos dois sítios.
 *
 * O juízo por área (o que correu bem, o que há a trabalhar) vem da 1.ª
 * correcção e usa os mesmos títulos do resumo do step: são nomes de áreas, e as
 * frases são compostas aqui. Sem nada firme a dizer, as secções não aparecem.
 */
import React, { useRef } from "react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { useDialogFocus } from "../../../hooks/ui/useDialogFocus";
import { plainText, renderBold } from "../assessment/utils/markdown";
import type { LessonScore } from "../../../lib/practiceLesson";
import type { AreaFeedback } from "../../../lib/practiceBank";

/** Uma secção de áreas do relatório: o título e os nomes, um por linha. */
const Areas: React.FC<{ title: string; areas: string[] }> = ({ title, areas }) => (
  <div>
    <h4 className="text-white/60 text-xs font-black uppercase tracking-[0.2em] mb-2">{title}</h4>
    <ul className="space-y-1">
      {areas.map((area) => (
        <li key={area} lang="en" className="text-white text-sm font-bold">
          {area}
        </li>
      ))}
    </ul>
  </div>
);

/** Props do `PracticeExerciseCompleteModal`. */
export interface PracticeExerciseCompleteModalProps {
  /** Com false, o componente não desenha nada. */
  isOpen: boolean;
  /** Tema do exercício concluído, como o cartão o mostra (em inglês). */
  topic: string;
  /** Acertos à primeira correcção; null num exercício sem pontuação. */
  score: LessonScore | null;
  /** Juízo por área da 1.ª correcção; null quando não há nada firme a dizer. */
  feedback?: AreaFeedback | null;
  /** Chamado ao carregar no botão, o único fecho do modal. */
  onReturn: () => void;
}

/**
 * Desenha os parabéns, o tema do exercício, a pontuação da 1.ª correcção e o
 * botão de voltar, com o foco preso no diálogo enquanto ele está aberto.
 */
const PracticeExerciseCompleteModal: React.FC<PracticeExerciseCompleteModalProps> = ({
  isOpen,
  topic,
  score,
  feedback = null,
  onReturn,
}) => {
  const { t } = useTranslation();
  // O foco entra no diálogo e fica lá; só sai pelo botão.
  const dialogRef = useRef<HTMLDivElement>(null);
  useDialogFocus(dialogRef, isOpen);
  if (!isOpen) return null;

  return (
    <div
      ref={dialogRef}
      tabIndex={-1}
      role="dialog"
      aria-modal="true"
      aria-labelledby="practice-exercise-complete-title"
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
              id="practice-exercise-complete-title"
              className="text-white font-black text-xl uppercase tracking-tight"
            >
              {t("practiceExerciseDoneTitle")}
            </h3>
            <p
              lang="en"
              className="text-emerald-300 text-sm font-black uppercase tracking-[0.2em] mt-2"
              title={plainText(topic)}
            >
              {renderBold(topic)}
            </p>
          </div>

          {/* Acertos à primeira e juízo por área */}
          {(score || feedback) && (
            <div className="px-8 pb-6 space-y-4">
              {score && (
                <div className="flex items-baseline gap-2">
                  <span className="text-emerald-300 text-2xl font-black tabular-nums">
                    {score.correct}/{score.total}
                  </span>
                  <span className="text-white/60 text-xs font-bold uppercase tracking-widest">
                    {t("scriptSummaryFirstTry")}
                  </span>
                </div>
              )}
              {feedback && feedback.strong.length > 0 && (
                <Areas title={t("scriptSummaryStrengths")} areas={feedback.strong} />
              )}
              {feedback && feedback.to_work_on.length > 0 && (
                <Areas title={t("scriptSummaryToImprove")} areas={feedback.to_work_on} />
              )}
            </div>
          )}

          {/* Botão único */}
          <div className="px-8 pb-8">
            <button
              type="button"
              onClick={onReturn}
              className="w-full py-4 bg-indigo-700 hover:bg-indigo-800 text-white font-black rounded-2xl uppercase text-xs tracking-widest active:scale-95 transition-all"
            >
              {t("practiceBackToExercises")}
            </button>
          </div>

          <div className="h-1 w-full bg-gradient-to-r from-emerald-500/40 via-teal-400/40 to-emerald-500/40" />
        </div>
      </div>
    </div>
  );
};

export default PracticeExerciseCompleteModal;
