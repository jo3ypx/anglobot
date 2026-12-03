// src/components/chat/assessment/progress_check/exercises/reading_use_of_english/GrammarMultipleChoice.tsx
//
// Reading do Progress Check com frases soltas, cada uma com uma lacuna [[N]] e
// opções de escolha múltipla.

import React from "react";
import { renderStemWithGaps } from "../../../utils/markdown";
import { OptionButton } from "../../../shared/ui/OptionButton";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ProgressCheckExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha uma frase por pergunta, com a lacuna [[N]] como espaço visual, e as
 * opções por baixo.
 */
export const GrammarMultipleChoice: React.FC<ProgressCheckExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  type Question = { number: number; stem: string; options: Record<string, string> };
  const content = exercise.content as { questions: Question[] };

  return (
    <div className="space-y-4">
      {(content.questions ?? []).map((q) => {
        const qKey = `${exercise.exercise_number}-${q.number}`;
        return (
          <div key={q.number} className="exercise-block p-4 space-y-2">
            <p className="exercise-body-text">
              <span className="text-indigo-300 font-black mr-1">{q.number}.</span>
              {renderStemWithGaps(q.stem, q.options, answers[qKey] ?? "", t("blankAria"))}
            </p>
            <div className="space-y-1.5 pl-2">
              {Object.entries(q.options).map(([key, text]) => (
                <OptionButton
                  key={key}
                  questionKey={qKey}
                  optionKey={key}
                  optionText={text}
                  selected={answers[qKey] === key}
                  onSelect={onSelect}
                />
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
};
