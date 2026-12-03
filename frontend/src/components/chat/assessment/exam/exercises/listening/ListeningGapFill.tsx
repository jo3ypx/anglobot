// src/components/chat/assessment/exam/exercises/listening/ListeningGapFill.tsx
//
// Listening do exame com frases para completar: título e contexto opcionais,
// leitor de áudio e um campo de texto por frase.

import { renderBold } from "../../../utils/markdown";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ExamListeningViewProps } from "../../exerciseProps";

/**
 * Desenha o título e o contexto quando existem, o leitor de áudio e um campo
 * de texto por frase.
 */
export const ListeningGapFill: React.FC<ExamListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  const { t } = useTranslation();
  type Item = { number: number; sentence: string };
  const content = exercise.content as {
    audio_file: string;
    plays_allowed?: number;
    title?: string;
    context?: string;
    items: Item[];
  };

  return (
    <div className="space-y-5">
      {content.title && (
        <h2 className="text-indigo-300 font-black text-lg text-center">
          {content.title}
        </h2>
      )}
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
      <div className="space-y-3">
        {(content.items ?? []).map((item) => {
          const qKey = `${exercise.exercise_number}-${item.number}`;
          return (
            <div
              key={item.number}
              className="flex items-center gap-3 p-3 rounded-xl bg-black/20 border border-white/10"
            >
              <span className="text-indigo-300 font-black shrink-0">{item.number}.</span>
              <p className="text-white/90 text-lg flex-1">{item.sentence.replace(/\[\[\d+\]\]/, "___")}</p>
              <input
                type="text"
                value={answers[qKey] ?? ""}
                onChange={(e) => onSelect(qKey, e.target.value)}
                placeholder={t("typeYourAnswerPlaceholder")}
                aria-label={t("answerForQuestion").replace("{number}", String(item.number))}
                className="w-40 shrink-0 px-3 py-2 rounded-lg bg-white/5 border border-white/40 text-white placeholder-white/30 focus:outline-none focus:border-indigo-400/60"
              />
            </div>
          );
        })}
      </div>
    </div>
  );
};
