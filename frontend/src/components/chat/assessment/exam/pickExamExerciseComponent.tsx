// src/components/chat/assessment/exam/pickExamExerciseComponent.tsx
//
// Escolhe o componente de cada exercício do exame a partir de `exercise_type`.
// Tipos sem componente mostram um aviso.

import type { ReactNode } from "react";
import type { ExamExerciseInputProps } from "./exerciseProps";
import { MultipleChoiceCloze } from "./exercises/reading_use_of_english/MultipleChoiceCloze";
import { GrammarMultipleChoice } from "./exercises/reading_use_of_english/GrammarMultipleChoice";
import { OpenCloze } from "./exercises/reading_use_of_english/OpenCloze";
import { WordFormation } from "./exercises/reading_use_of_english/WordFormation";
import { KeyWordTransformation } from "./exercises/reading_use_of_english/KeyWordTransformation";
import { PictureMultipleChoice } from "./exercises/listening/PictureMultipleChoice";
import { NoteCompletion } from "./exercises/listening/NoteCompletion";
import { ListeningGapFill } from "./exercises/listening/ListeningGapFill";
import { MultipleChoiceExtracts } from "./exercises/listening/MultipleChoiceExtracts";
import { SentenceCompletion } from "./exercises/listening/SentenceCompletion";
import { MultipleChoiceLong } from "./exercises/listening/MultipleChoiceLong";
import { MultipleMatching } from "./exercises/listening/MultipleMatching";
import { MultipleMatchingSimple } from "./exercises/listening/MultipleMatchingSimple";
import { MultipleSelect } from "./exercises/listening/MultipleSelect";
import { MultipleChoiceShortExtracts } from "./exercises/listening/MultipleChoiceShortExtracts";
import { SimpleMatching } from "./exercises/listening/SimpleMatching";
import { MultipleChoiceContextItems } from "./exercises/listening/MultipleChoiceContextItems";
import { MultipleChoiceReading } from "./exercises/reading_use_of_english/MultipleChoiceReading";
import { ReadingShortTexts } from "./exercises/reading_use_of_english/ReadingShortTexts";
import { ReadingMultipleMatching } from "./exercises/reading_use_of_english/ReadingMultipleMatching";
import { ReadingMultipleMatchingOptions } from "./exercises/reading_use_of_english/ReadingMultipleMatchingOptions";
import { ReadingGappedTextOptions } from "./exercises/reading_use_of_english/ReadingGappedTextOptions";
import { WritingEssay } from "./exercises/writing/WritingEssay";
import { EssayNotesOpinions } from "./exercises/writing/EssayNotesOpinions";
import { EssayNotes } from "./exercises/writing/EssayNotes";
import { WritingTaskChoice } from "./exercises/writing/WritingTaskChoice";
import { GuidedEmail } from "../shared/exercises/GuidedEmail";
import { PictureStory } from "./exercises/writing/PictureStory";
import { EmailWithNotes } from "./exercises/writing/EmailWithNotes";
import { Interview } from "./exercises/speaking/Interview";
import { LongTurn } from "./exercises/speaking/LongTurn";
import { IllustratedCollaborativeTask } from "./exercises/speaking/IllustratedCollaborativeTask";
import { CollaborativeTask } from "./exercises/speaking/CollaborativeTask";
import { PictureDiscussionDescription } from "./exercises/speaking/PictureDiscussionDescription";
import { PictureDiscussion } from "./exercises/speaking/PictureDiscussion";
import { UnsupportedExerciseNotice } from "../shared/ui/UnsupportedExerciseNotice";

/**
 * Devolve o componente do tipo do exercício, já com as props que ele precisa.
 * Um `exercise_type` sem componente devolve o aviso de tipo não suportado, em
 * vez de nada — o módulo continua a poder ser feito.
 *
 * @param params Tudo o que um exercício do exame pode precisar
 *   (`ExamExerciseInputProps`); cada tipo recebe só a parte que lhe interessa.
 */
export function pickExamExerciseComponent(params: ExamExerciseInputProps): ReactNode {
  const {
    exercise,
    answers,
    onSelect,
    audioPlaysUsed,
    onAudioPlay,
    level,
    sessionId,
  } = params;

  switch (exercise.exercise_type) {
    case "picture_multiple_choice":
      return (
        <PictureMultipleChoice
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          audioPlaysUsed={audioPlaysUsed}
          onAudioPlay={onAudioPlay}
        />
      );
    case "note_completion":
      return (
        <NoteCompletion
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          audioPlaysUsed={audioPlaysUsed}
          onAudioPlay={onAudioPlay}
        />
      );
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
    case "simple_matching":
      return (
        <SimpleMatching
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          audioPlaysUsed={audioPlaysUsed}
          onAudioPlay={onAudioPlay}
        />
      );
    case "reading_short_texts":
      return (
        <ReadingShortTexts exercise={exercise} answers={answers} onSelect={onSelect} />
      );
    case "reading_multiple_matching":
      return (
        <ReadingMultipleMatching exercise={exercise} answers={answers} onSelect={onSelect} />
      );
    case "reading_multiple_matching_options":
      return (
        <ReadingMultipleMatchingOptions
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
        />
      );
    case "guided_email":
      return (
        <GuidedEmail exercise={exercise} answers={answers} onSelect={onSelect} />
      );
    case "email_with_notes":
      return (
        <EmailWithNotes exercise={exercise} answers={answers} onSelect={onSelect} />
      );
    case "guided_personal_writing":
      // guided_personal_writing tem o mesmo conteúdo que guided_email (sem
      // `source`).
      return (
        <GuidedEmail exercise={exercise} answers={answers} onSelect={onSelect} />
      );
    case "picture_story":
      return (
        <PictureStory
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
        />
      );
    case "multiple_choice_extracts":
      return (
        <MultipleChoiceExtracts
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          audioPlaysUsed={audioPlaysUsed}
          onAudioPlay={onAudioPlay}
        />
      );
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
    case "multiple_choice_context_items":
      return (
        <MultipleChoiceContextItems
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          audioPlaysUsed={audioPlaysUsed}
          onAudioPlay={onAudioPlay}
        />
      );
    case "listening_gap_fill":
      return (
        <ListeningGapFill
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          audioPlaysUsed={audioPlaysUsed}
          onAudioPlay={onAudioPlay}
        />
      );
    case "multiple_matching_simple":
      return (
        <MultipleMatchingSimple
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          audioPlaysUsed={audioPlaysUsed}
          onAudioPlay={onAudioPlay}
        />
      );
    case "multiple_select":
      return (
        <MultipleSelect
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          audioPlaysUsed={audioPlaysUsed}
          onAudioPlay={onAudioPlay}
        />
      );
    case "grammar_multiple_choice":
      return (
        <GrammarMultipleChoice
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
        />
      );
    case "multiple_matching":
      return (
        <MultipleMatching
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          audioPlaysUsed={audioPlaysUsed}
          onAudioPlay={onAudioPlay}
        />
      );
    case "multiple_choice_cloze":
      return (
        <MultipleChoiceCloze
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
        />
      );
    case "open_cloze":
      return (
        <OpenCloze
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
        />
      );
    case "word_formation":
      return (
        <WordFormation
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
        />
      );
    case "key_word_transformation":
      return (
        <KeyWordTransformation
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
        />
      );
    case "multiple_choice_reading":
      return (
        <MultipleChoiceReading
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
        />
      );
    case "reading_gapped_text_options":
      return (
        <ReadingGappedTextOptions
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
        />
      );
    case "essay":
      return (
        <WritingEssay
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
        />
      );
    case "essay_notes_opinions":
      return (
        <EssayNotesOpinions
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
        />
      );
    case "essay_notes":
      return (
        <EssayNotes
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
        />
      );
    case "writing_task_choice":
      return (
        <WritingTaskChoice
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
        />
      );
    case "interview":
      // Tempo da entrevista por nível: 240 s no A1 e A2 (13-14 perguntas), 180 s
      // no B1, 150 s no B2 e 120 s no C1 e C2.
      return (
        <Interview
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          sessionId={sessionId}
          durationSeconds={
            level === "A1" || level === "A2"
              ? 240
              : level === "B1"
                ? 180
                : level === "B2"
                  ? 150
                  : 120
          }
        />
      );
    case "picture_discussion":
      return (
        <PictureDiscussion
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          sessionId={sessionId}
        />
      );
    case "picture_discussion_description":
      // picture_discussion_description (Speaking do A1): imagens, instrução e
      // perguntas.
      return (
        <PictureDiscussionDescription
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          sessionId={sessionId}
          durationSeconds={level === "B1" ? 90 : 180}
        />
      );
    case "long_turn":
      return (
        <LongTurn
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          sessionId={sessionId}
        />
      );
    case "collaborative_task":
      return (
        <CollaborativeTask
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          sessionId={sessionId}
        />
      );
    case "illustrated_collaborative_task":
      return (
        <IllustratedCollaborativeTask
          exercise={exercise}
          answers={answers}
          onSelect={onSelect}
          sessionId={sessionId}
        />
      );
    default:
      return <UnsupportedExerciseNotice exerciseType={exercise.exercise_type} tone="muted" />;
  }
}
