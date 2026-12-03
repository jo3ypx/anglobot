// src/components/chat/assessment/exam/exercises/listening/MultipleChoiceShortExtracts.tsx
//
// Listening do exame com extractos curtos: cada item tem o seu contexto, o
// seu áudio e uma pergunta de escolha múltipla.

import { renderBold } from "../../../utils/markdown";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { OptionButton } from "../../../shared/ui/OptionButton";
import type { ExamListeningViewProps } from "../../exerciseProps";

/**
 * Desenha um bloco por item, com o contexto, o leitor de áudio do item e as
 * opções da sua pergunta.
 */
export const MultipleChoiceShortExtracts: React.FC<ExamListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  type Item = {
    number: number; context: string; stem: string;
    options: Record<string, string>; audio_file: string;
  };
  const content = exercise.content as { plays_allowed?: number; items: Item[] };

  return (
    <div className="space-y-6">
      {(content.items ?? []).map((item) => {
        const qKey = `${exercise.exercise_number}-${item.number}`;
        return (
          <div key={item.number} className="exercise-block p-4 space-y-3">
            <p className="text-white/90 text-lg leading-relaxed">{item.context}</p>
            <ExamAudioPlayer
              src={item.audio_file}
              playsAllowed={content.plays_allowed ?? 2}
              playsUsed={audioPlaysUsed[item.audio_file] ?? 0}
              onPlayStart={() => onAudioPlay(item.audio_file)}
            />
            <p className="exercise-body-text">
              <span className="text-indigo-300 font-black mr-1">{item.number}.</span>
              {renderBold(item.stem)}
            </p>
            <div className="space-y-1.5 pl-2">
              {Object.entries(item.options ?? {}).map(([key, text]) => (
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
