// src/components/chat/assessment/exam/exercises/reading_use_of_english/ReadingMultipleMatching.tsx
//
// Multiple Matching do exame A1/A2: pessoas ou tópicos com fotografia e
// descrição, e perguntas às quais se associa cada um. Imagens que não carregam
// são substituídas por um aviso com o nome.

import { useState } from "react";
import { ImageOff } from "lucide-react";
import { API_BASE_URL, EXAM_MEDIA_PATH } from "../../../../../../lib/api";
import { renderBold } from "../../../utils/markdown";
import type { ExamExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha as pessoas com fotografia e descrição ao lado das perguntas, cada
 * uma com os botões das letras disponíveis.
 */
export const ReadingMultipleMatching: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  type Person = { letter: string; name: string; image: string; bio: string };
  type Question = { number: number; stem: string };
  const content = exercise.content as {
    title: string; allow_repeats: boolean; people: Person[]; questions: Question[];
  };
  const [failedImages, setFailedImages] = useState<Set<string>>(new Set());

  return (
    <div className="p-5 rounded-2xl bg-black/20 border border-white/10 space-y-5">
      <h2 className="text-indigo-300 font-black text-lg text-center">{content.title}</h2>

      <div className="grid md:grid-cols-2 gap-6 items-start">
        <div className="space-y-3 md:sticky md:top-4">
          {(content.people ?? []).map((p) => (
            <div key={p.letter} className="flex gap-4 p-4 rounded-2xl bg-black/20 border border-white/10">
              <div className="shrink-0 flex flex-col items-center gap-1.5 pt-16">
                {failedImages.has(p.letter) ? (
                  <div className="w-16 h-24 rounded-lg border-2 border-dashed border-white/20 flex items-center justify-center">
                    <ImageOff size={18} className="text-white/80" />
                  </div>
                ) : (
                  <img
                    src={`${API_BASE_URL}${EXAM_MEDIA_PATH}/${p.image}`}
                    alt={p.name}
                    className="w-16 h-24 rounded-lg object-cover border-2 border-indigo-400/40"
                    onError={() =>
                      setFailedImages((prev) => new Set(prev).add(p.letter))
                    }
                  />
                )}
                <span className="w-6 h-6 rounded-full bg-indigo-700 border border-indigo-400 text-white text-xs font-black flex items-center justify-center">
                  {p.letter}
                </span>
              </div>
              <div className="space-y-1">
                <p className="text-indigo-300 font-black text-base">{p.name}</p>
                <p className="text-white/80 text-base leading-relaxed">{renderBold(p.bio)}</p>
              </div>
            </div>
          ))}
        </div>

        <div className="space-y-5">
          {(content.questions ?? []).map((q) => {
            const qKey = `${exercise.exercise_number}-${q.number}`;
            return (
              <div key={q.number} className="space-y-2">
                <p className="exercise-body-text">
                  <span className="text-indigo-300 font-black mr-1">{q.number}.</span>
                  {renderBold(q.stem)}
                </p>
                <div className="flex gap-2 pl-2">
                  {(content.people ?? []).map((p) => {
                    const selected = answers[qKey] === p.letter;
                    return (
                      <button
                        key={p.letter}
                        onClick={() => onSelect(qKey, p.letter)}
                        className={`min-h-11 min-w-11 flex-1 flex items-center justify-center gap-2 px-3 py-2.5 rounded-xl border transition-all active:scale-[0.98] text-sm font-medium ${
                          selected
                            ? "bg-indigo-500/30 border-indigo-400/60 text-white"
                            : "bg-white/5 border-white/40 text-white/80 hover:bg-white/10 hover:border-white/40 hover:text-white"
                        }`}
                      >
                        <span
                          className={`w-6 h-6 rounded-full border-2 flex items-center justify-center text-xs font-black shrink-0 transition-all ${
                            selected
                              ? "bg-indigo-700 border-indigo-400 text-white"
                              : "bg-transparent border-white/20 text-white/80"
                          }`}
                        >
                          {p.letter}
                        </span>
                        {p.name}
                      </button>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
