// src/components/chat/assessment/exam/exercises/reading_use_of_english/GrammarMultipleChoice.tsx
//
// Frases soltas com uma lacuna [[N]] cada e três opções A/B/C (conteúdo de
// _parse_grammar_multiple_choice no backend).

import React from "react";
import { renderBold } from "../../../utils/markdown";
import { OptionButton } from "../../../shared/ui/OptionButton";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ExamExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha uma frase por pergunta, com a lacuna [[N]] como espaço visual, e as
 * três opções por baixo.
 */
export const GrammarMultipleChoice: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  type Question = {
    number: number;
    stem: string;
    options: Record<string, string>;
  };
  const content = exercise.content as { questions: Question[] };

  // renderBold não trata os marcadores [[N]]. A resposta vem dos botões A/B/C,
  // por isso a lacuna é só um espaço visual, sem campo de texto.
  const renderStemWithGaps = (stem: string, question: Question, chosen: string): React.ReactNode => {
    const parts = stem.split(/(\[\[\d+\]\])/g);
    return parts.map((part, i) => {
      if (/^\[\[\d+\]\]$/.test(part)) {
        // Com a opção escolhida, a frase lê-se completa no lugar da lacuna; sem
        // ela, fica o traço à espera da resposta.
        const text = question.options[chosen];
        return text ? (
          <span key={i} className="gap-fill-chosen">{renderBold(text)}</span>
        ) : (
          <span
            key={i}
            className="gap-fill-blank"
            aria-label={t("blankAria")}
          />
        );
      }
      return <React.Fragment key={i}>{renderBold(part)}</React.Fragment>;
    });
  };

  return (
    <div className="space-y-4">
      {(content.questions ?? []).map((q) => {
        const qKey = `${exercise.exercise_number}-${q.number}`;
        return (
          <div
            key={q.number}
            className="exercise-block p-4 space-y-2"
          >
            <p className="exercise-body-text">
              <span className="text-indigo-300 font-black mr-1">{q.number}.</span>
              {renderStemWithGaps(q.stem, q, answers[qKey] ?? "")}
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
