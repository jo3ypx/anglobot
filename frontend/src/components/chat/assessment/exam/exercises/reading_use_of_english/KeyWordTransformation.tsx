// src/components/chat/assessment/exam/exercises/reading_use_of_english/KeyWordTransformation.tsx
//
// Key Word Transformation do exame: frase original, palavra-chave e frase-modelo
// com a lacuna embutida. O marcador da palavra-chave e a lacuna são as peças de
// shared/ui, as mesmas do Progress Check e do banco do Practice.

import { renderBold } from "../../../utils/markdown";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { InlineGapInput } from "../../../shared/ui/InlineGapInput";
import { KeywordBadge } from "../../../shared/ui/KeywordBadge";
import type { ExamExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha, por pergunta, a frase original, a palavra-chave num marcador e a
 * frase-modelo com a lacuna embutida.
 */
export const KeyWordTransformation: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  const content = exercise.content as {
    questions: Array<{
      number: number;
      sentence: string;
      keyword: string;
      template: string;
      answer: string;
    }>;
  };

  // Frase-modelo com a lacuna "..........." substituída pela lacuna embutida
  // partilhada (InlineGapInput), com destaque quando tem resposta.
  const renderTemplate = (template: string, qNum: number) => {
    // Chave "{exercise_number}-{pergunta}".
    const qKey = `${exercise.exercise_number}-${qNum}`;
    const parts = template.split("...........");
    if (parts.length === 1) {
      return (
        <p className="text-white/90 text-lg leading-relaxed">{template}</p>
      );
    }
    return (
      <p className="flex items-center flex-wrap gap-1 text-white/90 text-lg leading-relaxed">
        <span>{parts[0]}</span>
        <InlineGapInput
          value={answers[qKey] ?? ""}
          onChange={(value) => onSelect(qKey, value)}
          ariaLabel={t("answerForQuestion").replace("{number}", String(qNum))}
        />
        {parts[1] && <span>{parts[1]}</span>}
      </p>
    );
  };

  return (
    <div className="space-y-4">
      {(content.questions ?? []).map((q) => (
        <div
          key={q.number}
          className="exercise-block p-4 space-y-3"
        >
          <p className="text-indigo-300 font-black text-xs uppercase tracking-widest">
            {t("questionNumberLabel").replace("{number}", String(q.number))}
          </p>
          <p className="text-white text-lg leading-relaxed font-medium">
            {renderBold(q.sentence)}
          </p>
          <div className="flex flex-col gap-2">
            <KeywordBadge keyword={q.keyword} />
            {renderTemplate(q.template, q.number)}
          </div>
        </div>
      ))}
    </div>
  );
};
