// src/components/chat/assessment/exam/exercises/speaking/PictureDiscussionDescription.tsx
//
// Speaking do exame (exercise_type "picture_discussion_description"): descrever
// pessoas a partir de fotografias separadas, com instrução e perguntas. Uma
// imagem que não carregue dá lugar a um aviso no lugar dela.
//
// As fotografias e o enunciado ficam acima; a sequência das perguntas é a do
// SpokenQuestionSequence.

import { useState } from "react";
import { ImageOff } from "lucide-react";
import { API_BASE_URL, EXAM_MEDIA_PATH } from "../../../../../../lib/api";
import { renderBold } from "../../../utils/markdown";
import { SpokenQuestionSequence } from "../../../shared/ui/SpokenQuestionSequence";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { imageAlt } from "../../../../../../lib/imageAlt";
import type { ExamSpeakingViewProps } from "../../exerciseProps";

/** Desenha as fotografias, o enunciado e a sequência das perguntas. */
export const PictureDiscussionDescription: React.FC<ExamSpeakingViewProps & {
  /** Guia de tempo da parte, em segundos; 180 por omissão (o B1 passa 90). */
  durationSeconds?: number;
}> = ({ exercise, answers, onSelect, sessionId, durationSeconds = 180 }) => {
  const { t } = useTranslation();
  const content = exercise.content as {
    images: string[];
    prompt: string;
    questions: string[];
  };
  const [failedImages, setFailedImages] = useState<Set<number>>(new Set());

  return (
    <div className="space-y-5">
      <div className="exercise-block p-4 space-y-3">
        <div
          className={`grid gap-3 ${
            content.images.length > 1 ? "grid-cols-2" : "grid-cols-1"
          }`}
        >
          {content.images.map((img, idx) =>
            failedImages.has(idx) ? (
              <div
                key={idx}
                className="aspect-square rounded-xl border border-dashed border-white/20 flex items-center justify-center gap-2 text-white/80 text-sm"
              >
                <ImageOff size={18} />
              </div>
            ) : (
              <img
                key={idx}
                src={`${API_BASE_URL}${EXAM_MEDIA_PATH}/${img}`}
                alt={imageAlt(
                  exercise.content,
                  img,
                  t("friendAlt").replace("{number}", String(idx + 1)),
                )}
                className="exercise-image"
                onError={() => setFailedImages((prev) => new Set(prev).add(idx))}
              />
            ),
          )}
        </div>
        {content.prompt && (
          <p className="exercise-prompt-text text-center">
            {renderBold(content.prompt)}
          </p>
        )}
      </div>

      <SpokenQuestionSequence
        questions={content.questions ?? []}
        questionKey={(index) => `${exercise.exercise_number}-${index + 1}`}
        answers={answers}
        onSelect={onSelect}
        sessionId={sessionId}
        durationSeconds={durationSeconds}
        resetKey={exercise.exercise_number}
        transitionEndpoint="/api/exam/speaking/transition/"
      />
    </div>
  );
};
