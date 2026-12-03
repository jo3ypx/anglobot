// src/components/chat/assessment/exam/exercises/listening/SentenceCompletion.tsx
//
// Listening do exame com frases para completar. Uma lacuna [[N]] na frase é
// mostrada como campo embutido; sem lacuna, o campo fica por baixo da frase.

import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { InlineGapInput } from "../../../shared/ui/InlineGapInput";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ExamListeningViewProps } from "../../exerciseProps";

/**
 * Desenha o leitor de áudio e as frases, com o campo embutido na lacuna
 * [[N]] ou, na sua falta, por baixo da frase.
 */
export const SentenceCompletion: React.FC<ExamListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  const { t } = useTranslation();
  type Sentence = { number: number; sentence: string };
  const content = exercise.content as {
    audio_file: string;
    plays_allowed?: number;
    sentences: Sentence[];
  };

  const renderSentence = (sentence: string, qNum: number) => {
    // Chave "{exercise_number}-{pergunta}": os números das perguntas
    // repetem-se entre exercícios (ver examAnswers em hooks/chat/exam/examTypes.ts).
    const qKey = `${exercise.exercise_number}-${qNum}`;
    const parts = sentence.split(/\[\[\d+\]\]/);
    if (parts.length === 1) {
      return (
        <div className="space-y-2">
          <p className="text-white text-lg leading-relaxed">
            <span className="text-indigo-300 font-black mr-2">{qNum}.</span>
            {sentence}
          </p>
          <input
            type="text"
            aria-label={t("answerForQuestion").replace("{number}", String(qNum))}
            value={answers[qKey] ?? ""}
            onChange={(e) => onSelect(qKey, e.target.value)}
            className="w-full max-w-xs bg-white/10 border border-white/40 rounded-xl px-4 py-2 text-white text-lg outline-none focus:border-indigo-400/60 focus:bg-white/15 transition-all placeholder:text-white/80 placeholder:italic"
          />
        </div>
      );
    }
    return (
      <p className="exercise-prose-line">
        <span className="text-indigo-300 font-black mr-1">{qNum}.</span>
        <span>{parts[0]}</span>
        {/* Lacuna sublinhada partilhada (shared/ui), a mesma da Key Word
            Transformation e do GappedText. */}
        <InlineGapInput
          value={answers[qKey] ?? ""}
          onChange={(value) => onSelect(qKey, value)}
          ariaLabel={t("answerForQuestion").replace("{number}", String(qNum))}
          minWidth="min-w-[7rem]"
        />
        {parts[1] && <span>{parts[1]}</span>}
      </p>
    );
  };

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
      <div className="space-y-4">
        {(content.sentences ?? []).map((s) => (
          <div
            key={s.number}
            className="exercise-block p-4"
          >
            {renderSentence(s.sentence, s.number)}
          </div>
        ))}
      </div>
    </div>
  );
};
