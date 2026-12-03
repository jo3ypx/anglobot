// src/components/chat/assessment/progress_check/exercises/listening/ChecklistAndWordChoice.tsx
//
// Listening do Progress Check com duas partes sobre o mesmo áudio: parte A
// (lista a assinalar) e parte B (escolha da palavra certa em cada frase).
// As instruções das duas partes passam por renderBold; os enunciados da parte B
// trazem uma lacuna [[N]] cada e passam por renderStemWithGaps. As reproduções
// do áudio são contadas fora do componente (useProgressCheckFlow.ts), para se
// manterem ao navegar entre exercícios.

import { renderBold, renderStemWithGaps } from "../../../utils/markdown";
import { OptionButton } from "../../../shared/ui/OptionButton";
import { PROGRESS_CHECK_MEDIA_PATH } from "../../../../../../lib/api";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ProgressCheckListeningViewProps } from "../../exerciseProps";

/**
 * Desenha o leitor de áudio, a lista da parte A (com o número de escolhas
 * limitado por `select_count`) e, por baixo, as frases da parte B.
 */
export const ChecklistAndWordChoice: React.FC<ProgressCheckListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  const { t } = useTranslation();
  type PartBQuestion = { number: number; stem: string; options: Record<string, string> };
  const content = exercise.content as {
    audio_file: string;
    plays_allowed?: number;
    part_a_instructions: string;
    options: Record<string, string>;
    select_count: number;
    part_b_instructions: string;
    part_b_questions: PartBQuestion[];
  };

  const partAKey = `${exercise.exercise_number}-A`;
  const selectedCountries = (answers[partAKey] ?? "").split(",").filter(Boolean);
  const selectCount = content.select_count ?? 1;

  const toggleCountry = (key: string) => {
    const isSelected = selectedCountries.includes(key);
    let next: string[];
    if (isSelected) {
      next = selectedCountries.filter((k) => k !== key);
    } else if (selectedCountries.length < selectCount) {
      next = [...selectedCountries, key];
    } else {
      next = selectedCountries;
    }
    onSelect(partAKey, next.join(","));
  };

  return (
    <div className="space-y-6">
      <StickyExerciseBar>
        <ExamAudioPlayer
          mediaPath={PROGRESS_CHECK_MEDIA_PATH}
          src={content.audio_file}
          playsAllowed={content.plays_allowed ?? 2}
          playsUsed={audioPlaysUsed[content.audio_file] ?? 0}
          onPlayStart={() => onAudioPlay(content.audio_file)}
        />
      </StickyExerciseBar>

      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <p className="text-white/90 text-base font-medium">{renderBold(content.part_a_instructions)}</p>
          <span className="exercise-small-badge">
            {selectedCountries.length}/{selectCount}
          </span>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-1.5">
          {Object.entries(content.options ?? {}).map(([key, text]) => (
            <OptionButton
              key={key}
              questionKey={partAKey}
              optionKey={key}
              optionText={text}
              selected={selectedCountries.includes(key)}
              onSelect={() => toggleCountry(key)}
            />
          ))}
        </div>
      </div>

      <div className="space-y-4">
        <p className="text-white/90 text-base font-medium">{renderBold(content.part_b_instructions)}</p>
        {(content.part_b_questions ?? []).map((q) => {
          const qKey = `${exercise.exercise_number}-${q.number}`;
          return (
            <div key={q.number} className="exercise-block p-4 space-y-2">
              <p className="exercise-body-text">
                <span className="text-indigo-300 font-black mr-1">{q.number}.</span>
                {renderStemWithGaps(q.stem, q.options, answers[qKey] ?? "", t("blankAria"))}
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
    </div>
  );
};
