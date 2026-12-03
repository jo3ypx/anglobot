/**
 * src/components/chat/assessment/progress_check/exercises/listening/MultipleChoiceShortExtracts.tsx
 *
 * Exercício de Listening do Progress Check com extractos curtos: cada item
 * tem o seu próprio áudio, contexto, pergunta e opções. As reproduções são
 * contadas por ficheiro de áudio (`audioPlaysUsed`, do fluxo), para não
 * voltarem a 0 ao sair do exercício e voltar.
 */

import { renderBold } from "../../../utils/markdown";
import { PROGRESS_CHECK_MEDIA_PATH } from "../../../../../../lib/api";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { OptionButton } from "../../../shared/ui/OptionButton";
import type { ProgressCheckListeningViewProps } from "../../exerciseProps";

/**
 * Desenha um bloco por extracto, com o contexto, o leitor de áudio do
 * extracto e as opções da sua pergunta.
 */
export const MultipleChoiceShortExtracts: React.FC<ProgressCheckListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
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
          <div key={item.number} className="exercise-block p-4 space-y-3">
            <p className="text-white/80 text-sm italic">{item.context}</p>
            <ExamAudioPlayer
              mediaPath={PROGRESS_CHECK_MEDIA_PATH}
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
