// src/components/chat/assessment/progress_check/pickProgressCheckExerciseComponent.tsx
//
// Escolhe o componente de cada exercício do Progress Check a partir de
// `exercise_type`. É separado do pickExamExerciseComponent porque os tipos do
// Progress Check (ProgressCheckExercise.EXERCISE_TYPE_CHOICES no backend) não
// são os do exame. Tipos sem componente mostram um aviso.

import type { ReactNode } from "react";
import { GuidedEmail } from "../shared/exercises/GuidedEmail";
import type { ProgressCheckExerciseInputProps } from "./exerciseProps";
import { InterviewAndPictureDiscussion } from "./exercises/speaking/InterviewAndPictureDiscussion";
import type { InterviewAndPictureDiscussionContent } from "./exercises/speaking/InterviewAndPictureDiscussion";
import { MultipleChoiceLong } from "./exercises/listening/MultipleChoiceLong";
import { MultipleChoiceShortExtracts } from "./exercises/listening/MultipleChoiceShortExtracts";
import { ChecklistAndWordChoice } from "./exercises/listening/ChecklistAndWordChoice";
import { SentenceCompletion } from "./exercises/listening/SentenceCompletion";
import { ParagraphMatching } from "./exercises/reading_use_of_english/ParagraphMatching";
import { MultipleChoiceReading } from "./exercises/reading_use_of_english/MultipleChoiceReading";
import { GrammarMultipleChoice } from "./exercises/reading_use_of_english/GrammarMultipleChoice";
import { KeyWordTransformation } from "./exercises/reading_use_of_english/KeyWordTransformation";
import { LetterCompletion } from "./exercises/reading_use_of_english/LetterCompletion";
import { SentenceMechanics } from "./exercises/writing/SentenceMechanics";
import { DiscussionAndAdvice } from "./exercises/speaking/DiscussionAndAdvice";
import type { DiscussionAndAdviceContent } from "./exercises/speaking/DiscussionAndAdvice";
import { PhotoDiscussionTask } from "./exercises/speaking/PhotoDiscussionTask";
import type { PhotoDiscussionTaskContent } from "./exercises/speaking/PhotoDiscussionTask";
import { UnsupportedExerciseNotice } from "../shared/ui/UnsupportedExerciseNotice";

/**
 * Devolve o componente do tipo do exercício, já com as props que ele precisa.
 * Um `exercise_type` sem componente devolve o aviso de tipo não suportado.
 *
 * @param params Tudo o que um exercício do Progress Check pode precisar
 *   (`ProgressCheckExerciseInputProps`); cada tipo recebe só a parte que lhe
 *   interessa.
 */
export function pickProgressCheckExerciseComponent(
  params: ProgressCheckExerciseInputProps,
): ReactNode {
  const { exercise, sessionId, answers, onSelect, onComplete, audioPlaysUsed, onAudioPlay } = params;

  switch (exercise.exercise_type) {
    case "interview_and_picture_discussion":
      return (
        <InterviewAndPictureDiscussion
          exerciseNumber={exercise.exercise_number}
          content={exercise.content as unknown as InterviewAndPictureDiscussionContent}
          sessionId={sessionId}
          answers={answers}
          onSelect={onSelect}
          onComplete={onComplete}
        />
      );

    case "multiple_choice_long":
      return (
        <MultipleChoiceLong
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          audioPlaysUsed={audioPlaysUsed}
          onAudioPlay={onAudioPlay}
        />
      );

    // Listening com extractos independentes, cada um com o seu áudio (B2 e C1).
    case "multiple_choice_short_extracts":
      return (
        <MultipleChoiceShortExtracts
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          audioPlaysUsed={audioPlaysUsed}
          onAudioPlay={onAudioPlay}
        />
      );

    case "key_word_transformation":
      return <KeyWordTransformation exercise={exercise} answers={answers} onSelect={onSelect} />;

    case "discussion_and_advice":
      return (
        <DiscussionAndAdvice
          exerciseNumber={exercise.exercise_number}
          content={exercise.content as unknown as DiscussionAndAdviceContent}
          sessionId={sessionId}
          answers={answers}
          onSelect={onSelect}
          onComplete={onComplete}
        />
      );

    // Speaking do C2: partes A e B faladas, como discussion_and_advice, mas com
    // fotografias.
    case "photo_discussion_task":
      return (
        <PhotoDiscussionTask
          exerciseNumber={exercise.exercise_number}
          content={exercise.content as unknown as PhotoDiscussionTaskContent}
          sessionId={sessionId}
          answers={answers}
          onSelect={onSelect}
          onComplete={onComplete}
        />
      );

    case "checklist_and_word_choice":
      return (
        <ChecklistAndWordChoice
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          audioPlaysUsed={audioPlaysUsed}
          onAudioPlay={onAudioPlay}
        />
      );

    // Listening do C2 sem lista de países: frases para completar, como no exame.
    case "sentence_completion":
      return (
        <SentenceCompletion
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          audioPlaysUsed={audioPlaysUsed}
          onAudioPlay={onAudioPlay}
        />
      );

    case "paragraph_matching":
      return <ParagraphMatching exercise={exercise} answers={answers} onSelect={onSelect} />;

    case "multiple_choice_reading":
      return <MultipleChoiceReading exercise={exercise} answers={answers} onSelect={onSelect} />;

    case "grammar_multiple_choice":
      return <GrammarMultipleChoice exercise={exercise} answers={answers} onSelect={onSelect} />;

    case "letter_completion":
      return <LetterCompletion exercise={exercise} answers={answers} onSelect={onSelect} />;

    // Frases a corrigir (sentence_mechanics, resposta exacta) e frases a reescrever
    // segundo a instrução (sentence_rewrite, avaliadas pelo LLM): a mesma UI, um
    // campo por frase.
    case "sentence_mechanics":
    case "sentence_rewrite":
      return <SentenceMechanics exercise={exercise} answers={answers} onSelect={onSelect} />;

    case "guided_personal_writing":
      // GuidedEmail com o mesmo conteúdo do exame
      // (context/task/notes/word_count); aqui `source` é sempre null.
      return <GuidedEmail exercise={exercise} answers={answers} onSelect={onSelect} />;

    // Resposta a uma mensagem recebida (B1): GuidedEmail mostra `source`, que
    // aqui vem sempre preenchido.
    case "message_reply":
      return <GuidedEmail exercise={exercise} answers={answers} onSelect={onSelect} />;

    // Writing do C1 e C2 sem notas: GuidedEmail esconde a secção de notas quando
    // `notes` é null.
    case "personal_writing":
      return <GuidedEmail exercise={exercise} answers={answers} onSelect={onSelect} />;

    // Tipo sem componente: aviso em vez de ecrã vazio.
    default:
      return <UnsupportedExerciseNotice exerciseType={exercise.exercise_type} tone="warning" />;
  }
}
