// src/components/chat/assessment/exam/exercises/reading_use_of_english/WordFormation.tsx
//
// Word Formation do exame: texto com lacunas (GappedText) e a palavra de base de
// cada lacuna.

import { GappedText } from "./GappedText";
import type { ExamExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha o título (quando existe) e passa o texto ao GappedText, que mostra
 * a palavra-base de cada lacuna. O `exercise_number` entra como prefixo dos
 * identificadores das lacunas.
 */
export const WordFormation: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  // Só o que o ecrã usa. As lacunas e as respectivas palavras-base vivem
  // dentro do próprio `text`, em marcadores [[N:BASE]] que o GappedText
  // interpreta.
  const content = exercise.content as {
    /** Título do texto; quando vazio, não se desenha cabeçalho. */
    title: string;
    /** Texto com os marcadores [[N:BASE]] de cada lacuna. */
    text: string;
  };

  return (
    <div className="space-y-4">
      <div className="p-5 rounded-2xl bg-black/20 border border-white/10">
        {content.title && (
          <h2 className="text-indigo-300 font-black text-lg text-center mb-5">
            {content.title}
          </h2>
        )}
        <GappedText
          text={content.text}
          answers={answers}
          onSelect={onSelect}
          exercisePrefix={exercise.exercise_number}
        />
      </div>
    </div>
  );
};
