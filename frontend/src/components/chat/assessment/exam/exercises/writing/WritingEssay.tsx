// src/components/chat/assessment/exam/exercises/writing/WritingEssay.tsx
//
// Writing do C2 Proficiency, Exercise 1: dois textos para resumir e avaliar num
// ensaio, com o limite de palavras e a caixa de escrita.

import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { renderBold } from "../../../utils/markdown";
import { WRITING_ESSAY_ANSWER_SUFFIX } from "./writingConstants";
import { ReferenceSplit } from "../../../shared/ui/ReferenceSplit";
import type { ExamExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha os dois textos de partida de um lado (ReferenceSplit) e a caixa de
 * escrita do outro, com a contagem de palavras.
 */
export const WritingEssay: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  const content = exercise.content as {
    word_count: string;
    input_texts: Array<{ title: string; text: string }>;
  };

  const answerKey = `${exercise.exercise_number}-${WRITING_ESSAY_ANSWER_SUFFIX}`;

  const wordCount = (answers[answerKey] ?? "")
    .trim()
    .split(/\s+/)
    .filter(Boolean).length;

  return (
    <ReferenceSplit
      referenceLabel={t("writingTaskView")}
      mainLabel={t("writingAnswerView")}
      reference={<div className="space-y-6">
      {/* O limite de palavras já vem completo do conteúdo (ex.: "240-280
          words in total"); não se acrescenta texto. */}
      {content.word_count && (
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-amber-500/15 border border-amber-500/30 text-amber-200 text-xs font-black uppercase tracking-widest">
          ✍️ {content.word_count}
        </div>
      )}

      {(content.input_texts ?? []).map((inputText, idx) => (
        <div
          key={idx}
          className="exercise-block p-5 space-y-3"
        >
          {inputText.title && (
            <p className="text-indigo-300 font-black text-sm uppercase tracking-widest text-center">
              {inputText.title}
            </p>
          )}
          <p className="text-white/90 text-lg leading-relaxed whitespace-pre-wrap">
            {renderBold(inputText.text)}
          </p>
        </div>
      ))}

      </div>}
    >
      <div className="space-y-2">
        <p className="label-eyebrow">
          {t("yourEssayLabel")}
        </p>
        <textarea
          value={answers[answerKey] ?? ""}
          onChange={(e) => onSelect(answerKey, e.target.value)}
          placeholder={t("writeYourEssayPlaceholder")}
          aria-label={t("yourEssayLabel")}
          rows={14}
          className="form-textarea"
        />
        <p className="text-indigo-300 text-sm font-bold text-right">
          {t("wordCount").replace("{count}", String(wordCount))}
        </p>
      </div>
    </ReferenceSplit>
  );
};
