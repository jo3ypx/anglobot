/**
 * src/components/chat/assessment/exam/ExamExercise.tsx
 *
 * Um exercício do exame: número, enunciado e o componente do tipo de
 * exercício (escolhido por `pickExamExerciseComponent`).
 */

import React from "react";
import type { ExamExerciseInputProps } from "./exerciseProps";
import type { AssessmentExerciseIndexProps } from "../shared/exerciseProps";
import { renderBold } from "../utils/markdown";
import { pickExamExerciseComponent } from "./pickExamExerciseComponent";

/**
 * Props do `ExamExercise`: as do exercício (`ExamExerciseInputProps`, que
 * seguem tal e qual para o componente do tipo) mais a posição no módulo, que
 * só este cabeçalho usa.
 */
interface ExamExerciseProps
  extends ExamExerciseInputProps,
    AssessmentExerciseIndexProps {}

/**
 * Desenha o número, o enunciado (com as dicas de interface que o tipo pedir) e
 * o componente escolhido para o tipo deste exercício.
 */
export const ExamExercise: React.FC<ExamExerciseProps> = ({
  exercise,
  exerciseIndex,
  answers,
  onSelect,
  audioPlaysUsed,
  onAudioPlay,
  level,
  sessionId,
}) => {
  return (
    <div className="w-full animate-in fade-in slide-in-from-bottom-4 duration-500">
      {/* Número do exercício e enunciado lado a lado. */}
      <div className="flex items-start gap-3 mb-4">
        <div className="exercise-number-badge">
          {exerciseIndex}
        </div>
        {exercise.instructions && (
          <p className="exercise-prompt-text pt-1">
            {renderBold(exercise.instructions)}
          </p>
        )}
      </div>

      <div className="sm:pl-12 sm:pr-12">
        {pickExamExerciseComponent({
          exercise,
          answers,
          onSelect,
          audioPlaysUsed,
          onAudioPlay,
          level,
          sessionId,
        })}
      </div>
    </div>
  );
};
