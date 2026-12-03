// src/components/chat/assessment/progress_check/exercises/listening/SentenceCompletion.tsx
//
// Listening do Progress Check com frases para completar (exercise_type
// "sentence_completion", C2). Uma lacuna [[N]] na frase é mostrada como campo
// embutido, como na SentenceCompletion do exame. As reproduções do áudio vêm do
// fluxo (useProgressCheckFlow), para não voltarem a 0 ao mudar de exercício.

import { renderBold } from "../../../utils/markdown";
import { PROGRESS_CHECK_MEDIA_PATH } from "../../../../../../lib/api";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { TextAnswerInput } from "../../../shared/ui/TextAnswerInput";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ProgressCheckListeningViewProps } from "../../exerciseProps";

/**
 * Desenha o leitor de áudio e as frases, com o campo embutido na lacuna
 * [[N]] ou, na sua falta, por baixo da frase.
 */
export const SentenceCompletion: React.FC<ProgressCheckListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  const { t } = useTranslation();
  type Sentence = { number: number; sentence: string };
  const content = exercise.content as {
    audio_file: string;
    plays_allowed?: number;
    sentences: Sentence[];
  };

  const renderSentence = (sentence: string, qNum: number) => {
    const qKey = `${exercise.exercise_number}-${qNum}`;
    const parts = sentence.split(/\[\[\d+\]\]/);
    if (parts.length === 1) {
      return (
        <div className="space-y-2">
          <p className="text-white text-lg leading-relaxed">
            <span className="text-indigo-300 font-black mr-2">{qNum}.</span>
            {renderBold(sentence)}
          </p>
          <TextAnswerInput
            value={answers[qKey] ?? ""}
            onChange={(val) => onSelect(qKey, val)}
            placeholder={t("yourAnswerPlaceholder")}
            ariaLabel={t("answerForQuestion").replace("{number}", String(qNum))}
          />
        </div>
      );
    }
    return (
      <p className="exercise-prose-line">
        <span className="text-indigo-300 font-black mr-1">{qNum}.</span>
        <span>{renderBold(parts[0])}</span>
        <input
          type="text"
          aria-label={t("answerForQuestion").replace("{number}", String(qNum))}
          value={answers[qKey] ?? ""}
          onChange={(e) => onSelect(qKey, e.target.value)}
          className={`inline-block min-w-[7rem] border-b-2 px-2 py-0.5 text-sm outline-none transition-colors ${
            answers[qKey]
              ? "bg-indigo-500/20 text-indigo-200 font-bold border-indigo-400/70"
              : "bg-white/10 text-white border-white/40 focus:border-indigo-400"
          }`}
        />
        {parts[1] && <span>{renderBold(parts[1])}</span>}
      </p>
    );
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
      {(content.sentences ?? []).map((s) => (
        <div key={s.number} className="exercise-block p-4">
          {renderSentence(s.sentence, s.number)}
        </div>
      ))}
    </div>
  );
};
