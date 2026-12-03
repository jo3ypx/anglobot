/**
 * src/components/chat/assessment/progress_check/exercises/listening/MultipleChoiceLong.tsx
 *
 * Exercício de Listening do Progress Check com um único áudio para várias
 * perguntas de escolha múltipla. As reproduções são contadas por ficheiro
 * de áudio (`audioPlaysUsed`, do fluxo), para não voltarem a 0 ao sair do
 * exercício e voltar.
 */

import { renderBold } from "../../../utils/markdown";
import { PROGRESS_CHECK_MEDIA_PATH } from "../../../../../../lib/api";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { OptionButton } from "../../../shared/ui/OptionButton";
import type { ProgressCheckListeningViewProps } from "../../exerciseProps";

/**
 * Desenha o leitor do áudio único e, por baixo, todas as perguntas de escolha
 * múltipla.
 */
export const MultipleChoiceLong: React.FC<ProgressCheckListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  type Question = { number: number; stem: string; options: Record<string, string> };
  const content = exercise.content as {
    audio_file: string;
    plays_allowed?: number;
    questions: Question[];
  };

  return (
    <div className="space-y-4">
      <StickyExerciseBar>
        <ExamAudioPlayer
          mediaPath={PROGRESS_CHECK_MEDIA_PATH}
          src={content.audio_file}
          playsAllowed={content.plays_allowed ?? 2}
          playsUsed={audioPlaysUsed[content.audio_file] ?? 0}
          onPlayStart={() => onAudioPlay(content.audio_file)}
        />
      </StickyExerciseBar>
      {(content.questions ?? []).map((q) => {
        const qKey = `${exercise.exercise_number}-${q.number}`;
        return (
          <div key={q.number} className="exercise-block p-4 space-y-2">
            <p className="exercise-body-text">
              <span className="text-indigo-300 font-black mr-1">{q.number}.</span>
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
