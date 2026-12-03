// src/components/chat/assessment/exam/exercises/listening/MultipleChoiceLong.tsx
//
// Listening do exame com um áudio longo e perguntas de escolha múltipla. O
// contexto e os enunciados passam por renderBold; a chave de cada resposta é
// "{exercise_number}-{número da pergunta}".

import { renderBold } from "../../../utils/markdown";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { OptionButton } from "../../../shared/ui/OptionButton";
import type { ExamListeningViewProps } from "../../exerciseProps";

/**
 * Desenha o contexto, o leitor do áudio longo e a lista de perguntas de
 * escolha múltipla.
 */
export const MultipleChoiceLong: React.FC<ExamListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  type Question = {
    number: number;
    stem: string;
    options: Record<string, string>;
  };
  const content = exercise.content as {
    audio_file: string;
    plays_allowed?: number;
    context?: string;
    questions: Question[];
  };

  return (
    <div className="space-y-4">
      {content.context && (
        <p className="text-white/90 text-lg italic p-3 rounded-xl bg-black/20 border border-white/10 leading-relaxed">
          {renderBold(content.context)}
        </p>
      )}
      <StickyExerciseBar>
        <ExamAudioPlayer
          src={content.audio_file}
          playsAllowed={content.plays_allowed ?? 2}
          playsUsed={audioPlaysUsed[content.audio_file] ?? 0}
          onPlayStart={() => onAudioPlay(content.audio_file)}
        />
      </StickyExerciseBar>
      {(content.questions ?? []).map((q) => {
        // Chave da resposta: "{exercise_number}-{número da pergunta}".
        const qKey = `${exercise.exercise_number}-${q.number}`;
        return (
          <div
            key={q.number}
            className="exercise-block p-4 space-y-2"
          >
            <p className="exercise-body-text">
              <span className="text-indigo-300 font-black mr-1">
                {q.number}.
              </span>
              {renderBold(q.stem)}
            </p>
            <div className="space-y-1.5 pl-2">
              {Object.entries(q.options).map(([key, text]) => (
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
