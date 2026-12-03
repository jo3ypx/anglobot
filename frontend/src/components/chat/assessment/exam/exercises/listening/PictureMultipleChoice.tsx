// src/components/chat/assessment/exam/exercises/listening/PictureMultipleChoice.tsx
//
// Listening do exame com perguntas cujas opções são imagens.

import { API_BASE_URL, EXAM_MEDIA_PATH } from "../../../../../../lib/api";
import { renderBold } from "../../../utils/markdown";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import type { ExamListeningViewProps } from "../../exerciseProps";

/**
 * Desenha um bloco por item, com o enunciado, o leitor de áudio do item e as
 * imagens das opções.
 */
export const PictureMultipleChoice: React.FC<ExamListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  type Option = { letter: string; description: string; image: string };
  type Item = {
    number: number; stem: string; answer: string;
    audio_file: string; options: Option[];
  };
  const content = exercise.content as { plays_allowed?: number; items: Item[] };

  return (
    <div className="space-y-6">
      {(content.items ?? []).map((item) => {
        const qKey = `${exercise.exercise_number}-${item.number}`;
        return (
          <div key={item.number} className="exercise-block p-4 space-y-3">
            <p className="exercise-body-text">
              <span className="text-indigo-300 font-black mr-1">{item.number}.</span>
              {renderBold(item.stem)}
            </p>
            <ExamAudioPlayer
              src={item.audio_file}
              playsAllowed={content.plays_allowed ?? 2}
              playsUsed={audioPlaysUsed[item.audio_file] ?? 0}
              onPlayStart={() => onAudioPlay(item.audio_file)}
            />
            <div className="grid grid-cols-3 gap-3">
              {(item.options ?? []).map((opt) => {
                const selected = answers[qKey] === opt.letter;
                return (
                  <button
                    key={opt.letter}
                    onClick={() => onSelect(qKey, opt.letter)}
                    className={`min-h-11 min-w-11 rounded-xl border-2 overflow-hidden transition-all text-left ${
                      selected
                        ? "border-indigo-400 bg-indigo-500/10"
                        : "border-white/40 bg-black/20 hover:border-white/40"
                    }`}
                  >
                    {/* A fotografia inteira dentro do quadrado, e não cortada
                        a preencher: é por um pormenor numa das pontas que o
                        aluno distingue as três opções do áudio. */}
                    <img
                      src={`${API_BASE_URL}${EXAM_MEDIA_PATH}/${opt.image}`}
                      alt={opt.description}
                      className="w-full aspect-square object-contain bg-white/5"
                    />
                    <div
                      className={`text-center py-1.5 text-xs font-black uppercase tracking-widest ${
                        selected ? "text-indigo-300" : "text-white/80"
                      }`}
                    >
                      {opt.letter}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        );
      })}
    </div>
  );
};
