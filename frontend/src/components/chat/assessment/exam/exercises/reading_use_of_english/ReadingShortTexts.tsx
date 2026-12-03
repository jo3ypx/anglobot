// src/components/chat/assessment/exam/exercises/reading_use_of_english/ReadingShortTexts.tsx
//
// Reading do exame com textos curtos (avisos, mensagens, emails), cada um com
// uma pergunta de escolha múltipla; o texto de origem é desenhado por
// ReadingShortTextSource.

import { renderBold } from "../../../utils/markdown";
import { OptionButton } from "../../../shared/ui/OptionButton";
import { ReadingShortTextSource } from "./ReadingShortTextSource";
import type { ExamExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha um bloco por texto curto: o texto no aspecto da sua fonte
 * (ReadingShortTextSource) e, por baixo, a pergunta e as opções.
 */
export const ReadingShortTexts: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  type Item = {
    number: number; source_type: string; source_heading: string | null;
    source_style: string | null; source_to: string | null; source_from: string | null;
    source_subject: string | null;
    source_text: string; source_align: string; stem: string; options: Record<string, string>;
  };
  const content = exercise.content as { items: Item[] };

  return (
    <div className="space-y-6">
      {(content.items ?? []).map((item) => {
        const qKey = `${exercise.exercise_number}-${item.number}`;
        return (
          <div key={item.number} className="p-5 rounded-2xl bg-black/20 border border-white/10">
            <ReadingShortTextSource
              sourceType={item.source_type}
              sourceHeading={item.source_heading}
              sourceStyle={item.source_style}
              sourceTo={item.source_to}
              sourceFrom={item.source_from}
              sourceSubject={item.source_subject}
              sourceText={item.source_text}
              sourceAlign={item.source_align}
            />
            <div className="space-y-2 mt-10">
              <p className="exercise-body-text">
                <span className="text-indigo-300 font-black mr-1">{item.number}.</span>
                {renderBold(item.stem)}
              </p>
              <div className="space-y-1.5 pl-2">
                {Object.entries(item.options ?? {}).map(([key, text]) => (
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
          </div>
        );
      })}
    </div>
  );
};
