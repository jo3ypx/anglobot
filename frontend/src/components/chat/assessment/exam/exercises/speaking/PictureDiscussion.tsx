// src/components/chat/assessment/exam/exercises/speaking/PictureDiscussion.tsx
//
// Speaking do exame A2, Exercise 2: uma imagem partilhada com perguntas de
// opinião e perguntas finais de preferência, uma de cada vez.
//
// A imagem e o enunciado ficam acima; a sequência das perguntas é a do
// SpokenQuestionSequence. As `opinions` vêm primeiro e as `final_questions`
// a seguir, na mesma lista.

import { API_BASE_URL, EXAM_MEDIA_PATH } from "../../../../../../lib/api";
import { SpokenQuestionSequence } from "../../../shared/ui/SpokenQuestionSequence";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { imageAlt } from "../../../../../../lib/imageAlt";
import type { ExamSpeakingViewProps } from "../../exerciseProps";

/** Desenha a imagem, o enunciado e a sequência das perguntas. */
export const PictureDiscussion: React.FC<ExamSpeakingViewProps> = ({
  exercise,
  answers,
  onSelect,
  sessionId,
}) => {
  const { t } = useTranslation();
  const content = exercise.content as {
    image: string;
    prompt: string;
    opinions: string[];
    final_questions: string[];
  };
  const questions = [
    ...(content.opinions ?? []),
    ...(content.final_questions ?? []),
  ];

  return (
    <div className="space-y-5">
      <div className="exercise-block p-4 space-y-3">
        <img
          src={`${API_BASE_URL}${EXAM_MEDIA_PATH}/${content.image}`}
          alt={imageAlt(exercise.content, content.image, t("discussionPictureAlt"))}
          className="exercise-image"
        />
        <p className="exercise-prompt-text text-center">{content.prompt}</p>
      </div>

      <SpokenQuestionSequence
        questions={questions}
        questionKey={(index) => `${exercise.exercise_number}-${index + 1}`}
        answers={answers}
        onSelect={onSelect}
        sessionId={sessionId}
        durationSeconds={180}
        resetKey={exercise.exercise_number}
        transitionEndpoint="/api/exam/speaking/transition/"
      />
    </div>
  );
};
