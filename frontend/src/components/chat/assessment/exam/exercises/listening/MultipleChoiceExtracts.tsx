// src/components/chat/assessment/exam/exercises/listening/MultipleChoiceExtracts.tsx
//
// Listening do exame com vários excertos curtos (até três), cada um com o seu
// áudio e perguntas de escolha múltipla.

import { renderBold } from "../../../utils/markdown";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { OptionButton } from "../../../shared/ui/OptionButton";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ExamListeningViewProps } from "../../exerciseProps";

/**
 * Desenha um bloco por excerto, com o contexto, o leitor de áudio do excerto
 * e as perguntas de escolha múltipla que lhe pertencem.
 */
export const MultipleChoiceExtracts: React.FC<ExamListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  const { t } = useTranslation();
  type Extract = {
    number: number;
    context: string;
    audio_file: string;
    questions: Array<{
      number: number;
      stem: string;
      options: Record<string, string>;
    }>;
  };
  const content = exercise.content as {
    extracts: Extract[];
    plays_allowed?: number;
  };

  const extracts = (content.extracts ?? []).slice(0, 3);

  return (
    <div className="space-y-6">
      {extracts.map((extract) => (
        <div
          key={extract.number}
          className="exercise-block p-4 space-y-3"
        >
          <p className="indigo-eyebrow-label">
            {t("extractLabel").replace("{number}", String(extract.number))}
          </p>
          <p className="text-white/90 text-lg italic leading-relaxed">
            {extract.context}
          </p>
          <ExamAudioPlayer
            src={extract.audio_file}
            playsAllowed={content.plays_allowed ?? 2}
            playsUsed={audioPlaysUsed[extract.audio_file] ?? 0}
            onPlayStart={() => onAudioPlay(extract.audio_file)}
          />
          {(extract.questions ?? []).map((q) => (
            <div key={q.number} className="space-y-2 pt-1">
              <p className="exercise-body-text">
                <span className="text-indigo-300 font-black mr-1">
                  {q.number}.
                </span>
                {renderBold(q.stem)}
              </p>
              <div className="space-y-1.5 pl-2">
                {(() => {
                  // Chave "{exercise_number}-{pergunta}", o formato usado na
                  // pontuação do backend (ver examAnswers em hooks/chat/exam/examTypes.ts).
                  const qKey = `${exercise.exercise_number}-${q.number}`;
                  return Object.entries(q.options).map(([key, text]) => (
                    <OptionButton
                      key={key}
                      questionKey={qKey}
                      optionKey={key}
                      optionText={text}
                      selected={answers[qKey] === key}
                      onSelect={onSelect}
                    />
                  ));
                })()}
              </div>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
};
