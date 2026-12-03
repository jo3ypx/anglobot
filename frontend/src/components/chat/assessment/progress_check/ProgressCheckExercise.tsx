/**
 * src/components/chat/assessment/progress_check/ProgressCheckExercise.tsx
 *
 * Um exercício do Progress Check: caixa, número, enunciado e o componente do
 * tipo de exercício (escolhido por `pickProgressCheckExerciseComponent`).
 *
 * A pontuação não passa por aqui: o módulo é submetido pelo `advanceModule`
 * do `useProgressCheckFlow.ts`.
 */

import React from "react";
import { renderBold } from "../utils/markdown";
import { pickProgressCheckExerciseComponent } from "./pickProgressCheckExerciseComponent";
import type { ProgressCheckExerciseInputProps } from "./exerciseProps";
import type { AssessmentExerciseIndexProps } from "../shared/exerciseProps";

/** Um exercício do Progress Check, como vem do servidor. */
export interface ProgressCheckExercise {
  /** Número do exercício no módulo; prefixa as chaves das respostas. */
  exercise_number: number;
  /** Tipo do exercício, que decide o componente que o desenha. */
  exercise_type: string;
  /** Enunciado, com o `**negrito**` do livro. */
  instructions: string;
  /** Conteúdo próprio do tipo; cada componente interpreta o seu formato. */
  content: Record<string, unknown>;
}

/**
 * Props do `ProgressCheckExercise`: as do exercício
 * (`ProgressCheckExerciseInputProps`, que seguem tal e qual para o componente
 * do tipo) mais a posição no módulo, que só este cabeçalho usa.
 */
interface ProgressCheckExerciseProps
  extends ProgressCheckExerciseInputProps,
    AssessmentExerciseIndexProps {}

/**
 * Desenha o número, o enunciado (com as dicas de interface que o tipo pedir) e
 * o componente escolhido para o tipo deste exercício.
 */
export const ProgressCheckExercise: React.FC<ProgressCheckExerciseProps> = ({
  exercise,
  exerciseIndex,
  sessionId,
  answers,
  onSelect,
  onComplete,
  audioPlaysUsed,
  onAudioPlay,
}) => {
  return (
    <div className="p-4 sm:p-6 rounded-2xl bg-black/20 border border-white/10">
      <div className="flex items-start gap-3 mb-4">
        <div className="exercise-number-badge">
          {exerciseIndex}
        </div>
        <p className="exercise-prompt-text pt-1">
          {renderBold(exercise.instructions)}
        </p>
      </div>
      <div className="sm:pl-12 sm:pr-4">
        {pickProgressCheckExerciseComponent({
          exercise,
          sessionId,
          answers,
          onSelect,
          onComplete,
          audioPlaysUsed,
          onAudioPlay,
        })}
      </div>
    </div>
  );
};
