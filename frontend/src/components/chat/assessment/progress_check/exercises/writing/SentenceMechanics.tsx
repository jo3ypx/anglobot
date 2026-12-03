// src/components/chat/assessment/progress_check/exercises/writing/SentenceMechanics.tsx
//
// Writing do Progress Check com frases para reescrever: cada frase original (com
// renderBold) tem um campo para a nova versão. Serve os tipos sentence_mechanics
// (corrigir maiúsculas, pontuação e erros) e sentence_rewrite (reescrever segundo
// a instrução do exercício).

import { renderBold } from "../../../utils/markdown";
import { TextAnswerInput } from "../../../shared/ui/TextAnswerInput";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ProgressCheckExerciseViewProps } from "../../exerciseProps";

/**
 * Uma caixa por pergunta: o número e a frase original em itálico, e por baixo
 * um campo para a nova versão. A chave de cada resposta é
 * "{exercise_number}-{número da pergunta}".
 */
export const SentenceMechanics: React.FC<ProgressCheckExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  type Question = { number: number; original: string };
  const content = exercise.content as { questions: Question[] };

  return (
    <div className="space-y-4">
      {(content.questions ?? []).map((q) => {
        const qKey = `${exercise.exercise_number}-${q.number}`;
        return (
          <div key={q.number} className="exercise-block p-4 space-y-2">
            <p className="text-white/80 text-base italic">
              <span className="text-indigo-300 font-black not-italic mr-1">{q.number}.</span>
              {renderBold(q.original)}
            </p>
            <TextAnswerInput
              value={answers[qKey] ?? ""}
              onChange={(val) => onSelect(qKey, val)}
              placeholder={t("rewriteTheSentencePlaceholder")}
              ariaLabel={t("answerForQuestion").replace("{number}", String(q.number))}
            />
          </div>
        );
      })}
    </div>
  );
};
