/**
 * src/components/chat/assessment/progress_check/exercises/speaking/InterviewAndPictureDiscussion.tsx
 *
 * Speaking do Progress Check (exercise_type
 * "interview_and_picture_discussion") num único cartão: Part A com perguntas
 * pessoais e Part B com perguntas sobre uma imagem. Cada resposta é gravada e
 * transcrita, uma pergunta de cada vez.
 *
 * Cada parte tem o seu guia de tempo (2 min na Part A, 3 min na Part B), que
 * avisa e não bloqueia: o limite duro é o relógio do módulo. Um guia a
 * bloquear a Part A prendia o aluno nela, porque é a resposta à última
 * pergunta da Part A que faz a passagem à Part B — e com ela o módulo inteiro
 * ficava sem saída.
 *
 * A sequência das perguntas, a confirmação da transcrição e o fecho de cada
 * parte são os do SpokenQuestionSequence, partilhado com o exame.
 */

import React, { useState } from "react";
import { ImageOff } from "lucide-react";
import { API_BASE_URL, PROGRESS_CHECK_MEDIA_PATH } from "../../../../../../lib/api";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { SpokenQuestionSequence } from "../../../shared/ui/SpokenQuestionSequence";
import { renderBold } from "../../../utils/markdown";
import { imageAlt, type WithImageAlts } from "../../../../../../lib/imageAlt";
import type { ProgressCheckSpokenViewProps } from "../../exerciseProps";

/** Endpoint de transcrição do Progress Check. */
const TRANSCRIBE_ENDPOINT = "/api/progress-check/speaking/transcribe/";

/** O `content` do exercício, como vem do backend. */
export interface InterviewAndPictureDiscussionContent {
  /** Enunciado da Part A, mostrado por cima das perguntas pessoais. */
  part_a_instructions: string;
  /** Perguntas pessoais da Part A, feitas uma de cada vez. */
  part_a_questions: string[];
  /** Enunciado da Part B, mostrado por cima da imagem. */
  part_b_instructions: string;
  /** Caminho da imagem da Part B, relativo a `PROGRESS_CHECK_MEDIA_PATH`. */
  image: string;
  /** Frase que situa a imagem, por baixo do enunciado da Part B. */
  context: string;
  /** Perguntas sobre a imagem, feitas uma de cada vez ao lado dela. */
  part_b_questions: string[];
  // part_b_answers NUNCA chega aqui — removido no backend antes do
  // payload sair (ver _strip_progress_check_exercise_answers,
  // services/progress_check/progress_check.py). Não declarado neste tipo de
  // propósito, para um erro de compilação apanhar cedo qualquer
  // tentativa acidental de o ler no frontend.
}

/**
 * Mostra a Part A e, quando ela fecha, a Part B ao lado da imagem.
 */
export const InterviewAndPictureDiscussion: React.FC<
  ProgressCheckSpokenViewProps<InterviewAndPictureDiscussionContent>
> = ({ exerciseNumber, content, sessionId, answers, onSelect, onComplete }) => {
  const { t } = useTranslation();
  const [part, setPart] = useState<"A" | "B">("A");
  // true quando a imagem falha a carregar; mostra o mesmo aviso que a imagem em
  // falta.
  const [imageFailed, setImageFailed] = useState(false);

  const questionsA = content.part_a_questions || [];
  const questionsB = content.part_b_questions || [];

  const imageSrc = content.image
    ? `${API_BASE_URL}${PROGRESS_CHECK_MEDIA_PATH}/${content.image}`
    : "";

  if (part === "A") {
    return (
      <div className="space-y-4">
        <p className="text-white/80 text-sm">
          {renderBold(content.part_a_instructions)}
        </p>
        <SpokenQuestionSequence
          questions={questionsA}
          questionKey={(index) => `${exerciseNumber}-A-${index + 1}`}
          answers={answers}
          onSelect={onSelect}
          sessionId={sessionId}
          durationSeconds={120}
          resetKey={`${exerciseNumber}-A`}
          transcribeEndpoint={TRANSCRIBE_ENDPOINT}
          onComplete={() => setPart("B")}
        />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <p className="text-white/80 text-sm">
        {renderBold(content.part_b_instructions)}
      </p>

      <div className="exercise-block p-4 space-y-3">
        {imageSrc && !imageFailed ? (
          <img
            src={imageSrc}
            alt={imageAlt(
              content as WithImageAlts,
              content.image,
              t("discussionPictureAlt"),
            )}
            className="exercise-image"
            onError={() => setImageFailed(true)}
          />
        ) : (
          // Sem imagem, ou com erro a carregá-la, mostra um aviso em vez do
          // <img>.
          <div className="w-full aspect-video rounded-xl border border-dashed border-white/20 flex items-center justify-center gap-2 text-white/80 text-sm">
            <ImageOff size={20} />
            {t("imageNotAvailableYet")}
          </div>
        )}
        {content.context && (
          <p className="exercise-prompt-text text-center">
            {renderBold(content.context)}
          </p>
        )}
      </div>

      <SpokenQuestionSequence
        questions={questionsB}
        questionKey={(index) => `${exerciseNumber}-B-${index + 1}`}
        answers={answers}
        onSelect={onSelect}
        sessionId={sessionId}
        durationSeconds={180}
        resetKey={`${exerciseNumber}-B`}
        transcribeEndpoint={TRANSCRIBE_ENDPOINT}
        onComplete={onComplete}
      />
    </div>
  );
};
