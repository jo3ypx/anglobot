// src/components/chat/assessment/exam/exercises/reading_use_of_english/ReadingGappedTextOptions.tsx
//
// Reading do exame com texto lacunado em que cada lacuna recebe uma frase da
// lista de opções: a resposta é a letra (A-H) da frase (conteúdo de
// _parse_reading_gapped_text_options no backend).
//
// As frases aparecem uma vez, completas, ao lado do texto (ReferenceSplit), e
// cada lacuna tem um selector com as letras e o texto das frases.

import React from "react";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { GapSelect } from "../../../shared/ui/GapSelect";
import { ReferenceSplit } from "../../../shared/ui/ReferenceSplit";
import type { ExamExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha a lista das frases ao lado do texto (ReferenceSplit) e um selector
 * em cada lacuna. Sem `allow_repeats`, uma frase já usada fica indisponível
 * nas outras lacunas.
 */
export const ReadingGappedTextOptions: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  type Gap = { number: number };
  const content = exercise.content as {
    title?: string;
    text: string;
    options: Record<string, string>;
    gaps: Gap[];
    allow_repeats: boolean;
  };

  const parts = content.text.split(/(\[\[\d+\]\])/g);

  // Sem allow_repeats, cada frase só pode ser usada uma vez: as letras já
  // escolhidas noutras lacunas ficam indisponíveis.
  const usedLetters = content.allow_repeats
    ? new Set<string>()
    : new Set(
        (content.gaps ?? [])
          .map((gap) => answers[`${exercise.exercise_number}-${gap.number}`])
          .filter(Boolean),
      );

  const optionEntries = Object.entries(content.options ?? {});

  const optionsList = (
    <div className="p-5 rounded-2xl bg-black/20 border border-white/10 space-y-3">
      <h3 className="label-eyebrow">{t("optionsLabel")}</h3>
      <ul className="space-y-3">
        {optionEntries.map(([letter, text]) => (
          <li key={letter} className="flex gap-2 text-white/90 text-lg leading-relaxed">
            <span className="font-black text-indigo-300 shrink-0">{letter}</span>
            <span>{text}</span>
          </li>
        ))}
      </ul>
    </div>
  );

  return (
    <ReferenceSplit
      reference={optionsList}
      referenceLabel={t("optionsLabel")}
      mainLabel={t("readingTextView")}
      referenceSide="right"
      defaultView="main"
    >
      <div className="space-y-4">
        {content.title && (
          <h2 className="text-indigo-300 font-black text-lg text-center">
            {content.title}
          </h2>
        )}
        <div className="p-5 rounded-2xl bg-black/20 border border-white/10 text-white/90 text-lg leading-loose whitespace-pre-wrap">
          {parts.map((part, idx) => {
            const m = part.match(/^\[\[(\d+)\]\]$/);
            if (!m) return <React.Fragment key={idx}>{part}</React.Fragment>;
            const number = parseInt(m[1], 10);
            const qKey = `${exercise.exercise_number}-${number}`;
            const chosen = answers[qKey] ?? "";
            return (
              <span key={idx} className="inline-flex items-center gap-1.5 mx-1 whitespace-normal">
                <span className="text-indigo-300 font-black text-xs">({number})</span>
                <GapSelect
                  value={chosen}
                  onChange={(value) => onSelect(qKey, value)}
                  ariaLabel={t("gapNumberLabel").replace("{number}", String(number))}
                  placeholder={t("chooseAnswerPlaceholder")}
                  maxWidthClass="max-w-[9rem]"
                  options={optionEntries.map(([letter, text]) => ({
                    value: letter,
                    label: `${letter}. ${text}`,
                    disabled: usedLetters.has(letter) && chosen !== letter,
                  }))}
                />
              </span>
            );
          })}
        </div>
      </div>
    </ReferenceSplit>
  );
};
