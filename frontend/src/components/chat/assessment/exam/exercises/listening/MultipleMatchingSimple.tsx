// src/components/chat/assessment/exam/exercises/listening/MultipleMatchingSimple.tsx
//
// Listening do exame em que cada pergunta é respondida por uma pessoa de uma
// lista partilhada, podendo a mesma pessoa servir várias perguntas. Formato
// lido por _parse_multiple_matching_simple (load_exam_exercises.py).

import { renderBold } from "../../../utils/markdown";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { OptionButton } from "../../../shared/ui/OptionButton";
import type { ExamListeningViewProps } from "../../exerciseProps";

/**
 * Desenha o leitor de áudio e, por pergunta, os botões das pessoas da lista
 * partilhada.
 */
export const MultipleMatchingSimple: React.FC<ExamListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  type Question = { number: number; stem: string };
  const content = exercise.content as {
    audio_file: string;
    plays_allowed?: number;
    people: Record<string, string>;
    questions: Question[];
  };
  const people = content.people ?? {};

  return (
    <div className="space-y-4">
      <StickyExerciseBar>
        <ExamAudioPlayer
          src={content.audio_file}
          playsAllowed={content.plays_allowed ?? 2}
          playsUsed={audioPlaysUsed[content.audio_file] ?? 0}
          onPlayStart={() => onAudioPlay(content.audio_file)}
        />
      </StickyExerciseBar>
      {(content.questions ?? []).map((q) => {
        const qKey = `${exercise.exercise_number}-${q.number}`;
        return (
          <div
            key={q.number}
            className="exercise-block p-4 space-y-2"
          >
            <p className="exercise-body-text">
              <span className="text-indigo-300 font-black mr-1">{q.number}.</span>
              {renderBold(q.stem)}
            </p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-1.5 pl-2">
              {Object.entries(people).map(([key, name]) => (
                <OptionButton
                  key={key}
                  questionKey={qKey}
                  optionKey={key}
                  optionText={name}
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
