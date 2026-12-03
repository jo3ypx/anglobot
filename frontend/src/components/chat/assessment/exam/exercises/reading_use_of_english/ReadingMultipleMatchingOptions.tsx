// src/components/chat/assessment/exam/exercises/reading_use_of_english/ReadingMultipleMatchingOptions.tsx
//
// Multiple Matching do exame em que os itens numerados têm fotografia e
// descrição e as opções (A-H) são só texto, com mais opções do que itens.
//
// As opções ficam ao lado dos itens (ReferenceSplit) em vez de no fim da página,
// para o aluno as ler sem descer e voltar a subir a cada item.

import { ReferenceSplit } from "../../../shared/ui/ReferenceSplit";
import { API_BASE_URL, EXAM_MEDIA_PATH } from "../../../../../../lib/api";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ExamExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha a lista das opções ao lado dos itens (ReferenceSplit); cada item tem
 * a sua fotografia, a sua descrição e os botões das letras.
 */
export const ReadingMultipleMatchingOptions: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  type Item = { number: number; image: string; description: string };
  const content = exercise.content as {
    title: string;
    allow_repeats: boolean;
    items: Item[];
    options: Record<string, string>;
  };

  // Sem `allow_repeats`, cada opção só pode ser escolhida para um item: as já
  // usadas ficam desactivadas nos outros.
  const usedLetters = content.allow_repeats
    ? new Set<string>()
    : new Set(
        (content.items ?? [])
          .map((item) => answers[`${exercise.exercise_number}-${item.number}`])
          .filter(Boolean),
      );

  const optionsList = (
    <div className="p-5 rounded-2xl bg-black/20 border border-white/10 space-y-3">
      <h3 className="label-eyebrow">{t("optionsLabel")}</h3>
      <ul className="space-y-3">
        {Object.entries(content.options ?? {}).map(([letter, text]) => (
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
      mainLabel={t("questionsView")}
      referenceSide="right"
      defaultView="main"
    >
    <div className="space-y-6">
      <h2 className="text-indigo-300 font-black text-lg text-center">{content.title}</h2>

      <div className="space-y-4">
        {(content.items ?? []).map((item) => {
          const qKey = `${exercise.exercise_number}-${item.number}`;
          return (
            <div
              key={item.number}
              className="flex gap-4 p-4 rounded-2xl bg-black/20 border border-white/10"
            >
              {item.image && (
                <img
                  src={`${API_BASE_URL}${EXAM_MEDIA_PATH}/${item.image}`}
                  alt=""
                  className="w-16 h-16 rounded-xl object-cover border-2 border-indigo-400/40 shrink-0"
                />
              )}
              <div className="flex-1 space-y-2">
                <p className="text-white/90 text-base leading-relaxed">
                  <span className="text-indigo-300 font-black mr-1">{item.number}.</span>
                  {item.description}
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {Object.keys(content.options ?? {}).map((letter) => {
                    const selected = answers[qKey] === letter;
                    const disabled = usedLetters.has(letter) && !selected;
                    return (
                      <button
                        key={letter}
                        onClick={() => onSelect(qKey, letter)}
                        disabled={disabled}
                        className={`min-h-11 min-w-11 w-9 h-9 rounded-full border-2 flex items-center justify-center text-sm font-black transition-all active:scale-95 ${
                          selected
                            ? "bg-indigo-700 border-indigo-400 text-white"
                            : disabled
                              ? "bg-transparent border-white/40 text-white/80 cursor-not-allowed"
                              : "bg-transparent border-white/40 text-white/80 hover:border-white/40 hover:text-white/80"
                        }`}
                      >
                        {letter}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          );
        })}
      </div>

    </div>
    </ReferenceSplit>
  );
};
