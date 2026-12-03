// src/components/chat/assessment/exam/exercises/writing/PictureStory.tsx
//
// Writing do exame a partir de uma imagem (`content.image`, relativa a
// EXAM_MEDIA_PATH): mostra a imagem, o limite de palavras e a caixa para
// escrever a história com a contagem de palavras.

import { API_BASE_URL, EXAM_MEDIA_PATH } from "../../../../../../lib/api";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { ReferenceSplit } from "../../../shared/ui/ReferenceSplit";
import { imageAlt } from "../../../../../../lib/imageAlt";
import type { ExamExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha a imagem e o limite de palavras de um lado (ReferenceSplit) e a
 * caixa de escrita do outro, com a contagem de palavras.
 */
export const PictureStory: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  const content = exercise.content as { image: string; word_count: string };
  const answerKey = `${exercise.exercise_number}-answer`;
  const answer = answers[answerKey] ?? "";
  const wordCount = answer.trim().split(/\s+/).filter(Boolean).length;

  return (
    <ReferenceSplit
      referenceLabel={t("writingTaskView")}
      mainLabel={t("writingAnswerView")}
      reference={<div className="space-y-6">
      <div className="exercise-block p-4">
        <img
          src={`${API_BASE_URL}${EXAM_MEDIA_PATH}/${content.image}`}
          alt={imageAlt(exercise.content, content.image, t("pictureStoryAlt"))}
          className="exercise-image"
        />
      </div>

      </div>}
    >
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <p className="label-eyebrow">{t("yourStoryLabel")}</p>
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-amber-500/15 border border-amber-500/30 text-amber-200 text-xs font-black uppercase tracking-widest">
            ✍️ {content.word_count}
          </div>
        </div>
        <textarea
          value={answer}
          onChange={(e) => onSelect(answerKey, e.target.value)}
          placeholder={t("writeYourStoryPlaceholder")}
          aria-label={t("yourStoryLabel")}
          rows={8}
          className="form-textarea"
        />
        <p className="text-indigo-300 text-sm font-bold text-right">{t("wordCount").replace("{count}", String(wordCount))}</p>
      </div>
    </ReferenceSplit>
  );
};
