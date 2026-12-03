// src/components/chat/assessment/progress_check/exercises/reading_use_of_english/MultipleChoiceReading.tsx
//
// Reading do Progress Check com texto e perguntas de escolha múltipla. As
// lacunas [[N]] do texto são mostradas como lacunas visuais, como em
// GrammarMultipleChoice.

import React from "react";
import { renderBold } from "../../../utils/markdown";
import { OptionButton } from "../../../shared/ui/OptionButton";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { ReferenceSplit } from "../../../shared/ui/ReferenceSplit";
import type { ProgressCheckExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha o texto ao lado das perguntas (ReferenceSplit), com as lacunas
 * [[N]] do texto mostradas como espaços visuais.
 */
export const MultipleChoiceReading: React.FC<ProgressCheckExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  type Question = { number: number; stem: string; options: Record<string, string> };
  const content = exercise.content as {
    title?: string;
    subtitle?: string;
    text: string;
    questions: Question[];
  };

  /** A pergunta de cada lacuna do texto, pelo número que o marcador traz. */
  const questionByNumber = new Map((content.questions ?? []).map((q) => [q.number, q]));

  const renderTextWithGaps = (para: string): React.ReactNode => {
    const parts = para.split(/(\[\[\d+\]\])/g);
    return parts.map((part, i) => {
      const m = part.match(/^\[\[(\d+)\]\]$/);
      if (m) {
        // A opção escolhida ao lado entra no texto, no sítio da lacuna: as
        // perguntas estão na outra coluna, e sem isto o texto ficava por
        // completar enquanto o aluno respondia a tudo.
        const question = questionByNumber.get(Number(m[1]));
        const chosen = question && answers[`${exercise.exercise_number}-${question.number}`];
        const text = question && chosen ? question.options[chosen] : undefined;
        return text ? (
          <span key={i} className="gap-fill-chosen">{renderBold(text)}</span>
        ) : (
          <span
            key={i}
            className="gap-fill-blank"
            aria-label={t("gapAria").replace("{number}", m[1])}
          />
        );
      }
      return <React.Fragment key={i}>{part}</React.Fragment>;
    });
  };

  return (
    <ReferenceSplit
      referenceLabel={t("readingTextView")}
      mainLabel={t("questionsView")}
      reference={<>
      <div className="p-5 rounded-2xl bg-black/20 border border-white/10">
        {content.title && (
          <h2 className="exercise-heading">{content.title}</h2>
        )}
        {content.subtitle && (
          <p className="exercise-italic-note">{renderBold(content.subtitle)}</p>
        )}
        <div className="space-y-2.5">
          {content.text.split("\n\n").map((para, i) => (
            <p key={i} className="text-white text-lg leading-snug whitespace-pre-line">
              {renderTextWithGaps(para)}
            </p>
          ))}
        </div>
      </div>

      </>}
    >
      <div className="space-y-6">
      {(content.questions ?? []).map((q) => {
        const qKey = `${exercise.exercise_number}-${q.number}`;
        return (
          <div key={q.number} className="exercise-block p-4 space-y-2">
            {q.stem && (
              <p className="exercise-body-text">
                <span className="text-indigo-300 font-black mr-1">{q.number}.</span>
                {renderBold(q.stem)}
              </p>
            )}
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
    </ReferenceSplit>
  );
};
