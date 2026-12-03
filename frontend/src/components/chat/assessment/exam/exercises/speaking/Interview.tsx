// src/components/chat/assessment/exam/exercises/speaking/Interview.tsx
//
// Speaking do exame, Exercise 1 (entrevista): perguntas pessoais, uma de cada
// vez, com a conversa até agora acima e uma frase do interlocutor entre elas.
//
// A sequência, o relógio-guia, a confirmação da transcrição e o fecho da parte
// são os do SpokenQuestionSequence, partilhado com as outras três vistas de
// perguntas faladas do exame.

import { SpokenQuestionSequence } from "../../../shared/ui/SpokenQuestionSequence";
import type { ExamSpeakingViewProps } from "../../exerciseProps";

/**
 * Desenha a entrevista. `durationSeconds` é o guia da parte inteira e não de
 * cada pergunta: o número de perguntas desce com o nível (A1 14, A2 13, B1 11,
 * B2 7, C1 4, C2 3) e os tempos seguem a janela da Part 1 do guião oficial.
 */
export const Interview: React.FC<ExamSpeakingViewProps & {
  /** Guia de tempo da parte inteira, em segundos. */
  durationSeconds?: number;
}> = ({ exercise, answers, onSelect, sessionId, durationSeconds = 120 }) => {
  const content = exercise.content as { questions: string[] };

  return (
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
  );
};
