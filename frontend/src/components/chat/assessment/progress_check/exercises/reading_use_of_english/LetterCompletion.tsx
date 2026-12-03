// src/components/chat/assessment/progress_check/exercises/reading_use_of_english/LetterCompletion.tsx
//
// Reading do Progress Check com palavras para completar: cada frase (com
// renderBold) tem um campo para a palavra em falta.

import { renderBold } from "../../../utils/markdown";
import { TextAnswerInput } from "../../../shared/ui/TextAnswerInput";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ProgressCheckExerciseViewProps } from "../../exerciseProps";

/**
 * Uma caixa por pergunta: o número, a frase com o negrito do livro
 * interpretado, e por baixo um campo de texto para a palavra em falta. A
 * chave de cada resposta é "{exercise_number}-{número da pergunta}".
 */
export const LetterCompletion: React.FC<ProgressCheckExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  type Question = { number: number; stem: string };
  const content = exercise.content as { questions: Question[] };

  return (
    <div className="space-y-4">
      {(content.questions ?? []).map((q) => {
        const qKey = `${exercise.exercise_number}-${q.number}`;
        return (
          <div key={q.number} className="exercise-block p-4 space-y-2">
            <p className="text-white text-lg leading-relaxed">
              <span className="text-indigo-300 font-black mr-1">{q.number}.</span>
              {renderBold(q.stem)}
            </p>
            <TextAnswerInput
              value={answers[qKey] ?? ""}
              onChange={(val) => onSelect(qKey, val)}
              placeholder={t("typeMissingWordPlaceholder")}
              ariaLabel={t("answerForQuestion").replace("{number}", String(q.number))}
            />
          </div>
        );
      })}
    </div>
  );
};
