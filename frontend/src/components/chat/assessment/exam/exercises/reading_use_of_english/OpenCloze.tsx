// src/components/chat/assessment/exam/exercises/reading_use_of_english/OpenCloze.tsx
//
// Open Cloze do exame: texto com lacunas (GappedText) de resposta livre.

import { GappedText } from "./GappedText";
import type { ExamExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha o título (quando existe) e passa o texto ao GappedText, que trata
 * das lacunas. O `exercise_number` entra como prefixo dos identificadores das
 * lacunas, para dois exercícios do mesmo módulo não colidirem.
 */
export const OpenCloze: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  // Só o que o ecrã usa. As lacunas vivem dentro do próprio `text`, em
  // marcadores [[N]] que o GappedText interpreta.
  const content = exercise.content as {
    /** Título do texto; quando vazio, não se desenha cabeçalho. */
    title: string;
    /** Texto com os marcadores [[N]] de cada lacuna. */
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
