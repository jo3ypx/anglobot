// src/components/chat/assessment/exam/exercises/writing/EssayNotesOpinions.tsx
//
// Writing do C1 Advanced, Exercise 1 (_parse_essay_notes_opinions no backend):
// rubrica, notas, opiniões e tarefa, sem textos de leitura. O ensaio do C2, com
// dois textos para resumir, é o WritingEssay.

import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { renderBold } from "../../../utils/markdown";
import { WRITING_ESSAY_ANSWER_SUFFIX } from "./writingConstants";
import { ReferenceSplit } from "../../../shared/ui/ReferenceSplit";
import type { ExamExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha a rubrica, as notas, as opiniões e a tarefa de um lado
 * (ReferenceSplit) e a caixa de escrita do outro, com a contagem de palavras.
 */
export const EssayNotesOpinions: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  const content = exercise.content as {
    word_count: string;
    rubric: string;
    notes_title: string;
    notes: string[];
    opinions_title: string;
    opinions: string[];
    task: string;
  };

  // Chave da resposta: sufixo fixo prefixado com exercise_number, para não
  // colidir com outro essay_notes_opinions no mesmo módulo.
  const answerKey = `${exercise.exercise_number}-${WRITING_ESSAY_ANSWER_SUFFIX}`;

  const wordCount = (answers[answerKey] ?? "")
    .trim()
    .split(/\s+/)
    .filter(Boolean).length;

  return (
    <ReferenceSplit
      referenceLabel={t("writingTaskView")}
      mainLabel={t("writingAnswerView")}
      reference={<div className="space-y-6">
      {content.word_count && (
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-amber-500/15 border border-amber-500/30 text-amber-200 text-xs font-black uppercase tracking-widest">
          {/* O `word_count` do livro já é a frase inteira ("220-260 words in
              total"): embrulhá-lo no rótulo do contador cola-lhe uma segunda
              palavra para "palavras". Os outros sete exercícios de escrita
              imprimem-no em cru, e este é o lugar onde isso se vê. */}
          ✍️ {content.word_count}
        </div>
      )}

      <div className="p-5 rounded-2xl bg-black/20 border border-white/10 space-y-5">
        {content.rubric && (
          <p className="text-white/90 text-lg leading-relaxed">
            {renderBold(content.rubric)}
          </p>
        )}

        {content.notes.length > 0 && (
          <div className="p-4 rounded-xl bg-white/5 border border-white/10 space-y-2">
            {content.notes_title && (
              <p className="text-indigo-300 font-black text-sm uppercase tracking-widest">
                {content.notes_title}
              </p>
            )}
            <ul className="space-y-1.5 list-disc list-inside">
              {content.notes.map((note, idx) => (
                <li key={idx} className="text-white/90 text-base">
                  {note}
                </li>
              ))}
            </ul>
          </div>
        )}

        {content.opinions.length > 0 && (
          <div className="p-4 rounded-xl bg-white/5 border border-white/10 space-y-2">
            {content.opinions_title && (
              <p className="text-indigo-300 font-black text-sm uppercase tracking-widest">
                {content.opinions_title}
              </p>
            )}
            <div className="space-y-2">
              {content.opinions.map((opinion, idx) => (
                <p
                  key={idx}
                  className="text-white/80 text-base italic leading-relaxed"
                >
                  "{opinion}"
                </p>
              ))}
            </div>
          </div>
        )}

        {content.task && (
          <p className="text-white/90 text-lg leading-relaxed font-medium">
            {renderBold(content.task)}
          </p>
        )}
      </div>

      </div>}
    >
      <div className="space-y-2">
        <p className="label-eyebrow">
          {t("yourEssayLabel")}
        </p>
        <textarea
          value={answers[answerKey] ?? ""}
          onChange={(e) => onSelect(answerKey, e.target.value)}
          placeholder={t("writeYourEssayPlaceholder")}
          aria-label={t("yourEssayLabel")}
          rows={14}
          className="form-textarea"
        />
        <p className="text-indigo-300 text-sm font-bold text-right">
          {t("wordCount").replace("{count}", String(wordCount))}
        </p>
      </div>
    </ReferenceSplit>
  );
};
