// src/components/chat/assessment/progress_check/exercises/reading_use_of_english/KeyWordTransformation.tsx
//
// Key Word Transformation do Progress Check: frase original, palavra-chave
// (quando existe) e frase-modelo com a lacuna "..........." substituída por um
// campo embutido, como no exame.

import { TextAnswerInput } from "../../../shared/ui/TextAnswerInput";
import { KeywordBadge } from "../../../shared/ui/KeywordBadge";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ProgressCheckExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha, por pergunta, a frase original, a palavra-chave num marcador
 * (quando existe) e a frase-modelo com o campo no lugar da lacuna.
 */
export const KeyWordTransformation: React.FC<ProgressCheckExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  type Question = {
    number: number;
    sentence: string;
    keyword: string;
    template: string;
  };
  const content = exercise.content as { questions: Question[] };

  const renderTemplate = (template: string, qNum: number) => {
    const qKey = `${exercise.exercise_number}-${qNum}`;
    const parts = template.split("...........");
    if (parts.length === 1) {
      return (
        <p className="text-white/80 text-base leading-relaxed">{template}</p>
      );
    }
    return (
      <div className="flex flex-wrap items-center gap-2 text-white/80 text-base leading-relaxed">
        <span>{parts[0]}</span>
        <div className="min-w-[220px] flex-1">
          <TextAnswerInput
            value={answers[qKey] ?? ""}
            onChange={(val) => onSelect(qKey, val)}
            placeholder={t("completeTheSentencePlaceholder")}
            ariaLabel={t("answerForQuestion").replace("{number}", String(qNum))}
          />
        </div>
        {parts[1] && <span>{parts[1]}</span>}
      </div>
    );
  };

  return (
    <div className="space-y-5">
      {(content.questions ?? []).map((q) => (
        <div key={q.number} className="exercise-block p-4 space-y-3">
          <p className="text-white text-lg leading-relaxed">
            <span className="text-indigo-300 font-black mr-1">{q.number}.</span>
            {q.sentence}
          </p>
          {/* O B1 não tem palavra-chave por item (keyword vem ""); o badge só
              aparece quando há palavra. */}
          {q.keyword && (
            <KeywordBadge keyword={q.keyword} />
          )}
          {renderTemplate(q.template, q.number)}
        </div>
      ))}
    </div>
  );
};
