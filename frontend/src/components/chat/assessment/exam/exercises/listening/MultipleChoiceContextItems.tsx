// src/components/chat/assessment/exam/exercises/listening/MultipleChoiceContextItems.tsx
//
// Listening do exame com itens independentes: cada um tem o seu contexto, a
// sua pergunta e o seu áudio (option_N_M.mp3), sem áudio partilhado. Formato
// lido por _parse_multiple_choice_context_items (load_exam_exercises.py).

import { renderBold } from "../../../utils/markdown";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { OptionButton } from "../../../shared/ui/OptionButton";
import type { ExamListeningViewProps } from "../../exerciseProps";

/**
 * Desenha um bloco por item, cada um com o seu contexto, o seu leitor de
 * áudio e as opções da sua pergunta.
 */
export const MultipleChoiceContextItems: React.FC<ExamListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  type Item = {
    number: number;
    context: string;
    stem: string;
    options: Record<string, string>;
    audio_file: string;
  };
  const content = exercise.content as { plays_allowed?: number; items: Item[] };

  return (
    <div className="space-y-5">
      {(content.items ?? []).map((item) => {
        const qKey = `${exercise.exercise_number}-${item.number}`;
        return (
          <div
            key={item.number}
            className="exercise-block p-4 space-y-3"
          >
            {item.context && (
              <p className="text-white/80 text-sm italic leading-relaxed">
                {item.context}
              </p>
            )}
            <StickyExerciseBar>
              <ExamAudioPlayer
                src={item.audio_file}
                playsAllowed={content.plays_allowed ?? 2}
                playsUsed={audioPlaysUsed[item.audio_file] ?? 0}
                onPlayStart={() => onAudioPlay(item.audio_file)}
              />
            </StickyExerciseBar>
            <p className="exercise-body-text">
              <span className="text-indigo-300 font-black mr-1">{item.number}.</span>
              {renderBold(item.stem)}
            </p>
            <div className="space-y-1.5 pl-2">
              {Object.entries(item.options).map(([key, text]) => (
                <OptionButton
                  key={key}
                  questionKey={qKey}
                  optionKey={key}
                  optionText={text}
                  selected={answers[qKey] === key}
                  onSelect={onSelect}
                />
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
};
