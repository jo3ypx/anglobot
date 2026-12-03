// src/components/chat/assessment/progress_check/exercises/reading_use_of_english/ParagraphMatching.tsx
//
// Reading do Progress Check: associar cada parágrafo a uma das etiquetas. O
// cabeçalho, os parágrafos, o rodapé e as etiquetas passam por renderBold.

import { renderBold } from "../../../utils/markdown";
import { OptionButton } from "../../../shared/ui/OptionButton";
import { ReferenceSplit } from "../../../shared/ui/ReferenceSplit";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ProgressCheckExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha o texto numerado ao lado das perguntas (ReferenceSplit); cada
 * parágrafo tem os botões das etiquetas disponíveis.
 */
export const ParagraphMatching: React.FC<ProgressCheckExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  type Paragraph = { number: number; text: string };
  type Label = { letter: string; text: string };
  const content = exercise.content as {
    header: string;
    paragraphs: Paragraph[];
    footer: string;
    labels: Label[];
  };

  return (
    <ReferenceSplit
      referenceLabel={t("readingTextView")}
      mainLabel={t("questionsView")}
      reference={<>
      <div className="p-5 rounded-2xl bg-black/20 border border-white/10 space-y-3">
        {content.header && <p className="text-white/90 text-lg">{renderBold(content.header)}</p>}
        {(content.paragraphs ?? []).map((p) => (
          <p key={p.number} className="text-white text-lg leading-relaxed">
            <span className="text-indigo-300 font-black mr-2">{p.number}</span>
            {renderBold(p.text)}
          </p>
        ))}
        {content.footer && (
          <p className="text-white/90 text-lg whitespace-pre-line">{renderBold(content.footer)}</p>
        )}
      </div>

      </>}
    >
      <div className="space-y-3">
        {(content.labels ?? []).map((label) => {
          const qKey = `${exercise.exercise_number}-${label.letter}`;
          const paragraphNumbers = (content.paragraphs ?? []).map((p) => p.number);
          return (
            <div key={label.letter} className="exercise-block p-4 space-y-2">
              <p className="text-white text-lg font-medium">
                <span className="text-indigo-300 font-black mr-1">{label.letter})</span>
                {renderBold(label.text)}
              </p>
              <div className="flex gap-1.5">
                {paragraphNumbers.map((n) => (
                  <OptionButton
                    key={n}
                    questionKey={qKey}
                    optionKey={String(n)}
                    optionText={String(n)}
                    selected={answers[qKey] === String(n)}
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
