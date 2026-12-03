// src/components/chat/assessment/exam/exercises/writing/EmailWithNotes.tsx
//
// Writing do exame com um email anotado: as notas escritas no corpo do email
// como "[[NOTE: ...]]" aparecem como balões junto ao texto, no mesmo cartão de
// email do GuidedEmail. Por baixo, a caixa para escrever a resposta.

import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { ReferenceSplit } from "../../../shared/ui/ReferenceSplit";
import type { ExamExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha o email com as anotações em balões de um lado (ReferenceSplit) e a
 * caixa de escrita do outro, com a contagem de palavras.
 */
export const EmailWithNotes: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  const content = exercise.content as {
    word_count: string;
    rubric: string;
    email: { from: string; to: string; subject: string; text: string };
  };
  const answerKey = `${exercise.exercise_number}-answer`;
  const answer = answers[answerKey] ?? "";
  const wordCount = answer.trim().split(/\s+/).filter(Boolean).length;

  // Divide o corpo em segmentos de texto normal e anotações
  // "[[NOTE: ...]]", para desenhar a anotação como um balão à parte
  // logo a seguir à frase a que se refere (tal como no papel real).
  const segments = content.email.text.split(/(\[\[NOTE:.*?\]\])/g);

  return (
    <ReferenceSplit
      referenceLabel={t("writingTaskView")}
      mainLabel={t("writingAnswerView")}
      reference={<div className="space-y-6">
      {content.rubric && (
        <p className="text-white/80 text-base leading-relaxed whitespace-pre-wrap">
          {content.rubric}
        </p>
      )}

      <div className="rounded-xl overflow-hidden border border-indigo-400/30 shadow-xl">
        <div className="bg-indigo-500/20 px-3 py-2 flex items-center gap-1.5 border-b border-indigo-400/30">
          <span className="w-2.5 h-2.5 rounded-full bg-red-400/70" />
          <span className="w-2.5 h-2.5 rounded-full bg-amber-400/70" />
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-400/70" />
          <span className="text-white/80 text-xs font-semibold ml-2">{t("mailWindowLabel")}</span>
        </div>
        <div className="bg-indigo-500/20">
          <div className="px-4 py-2.5 border-b border-indigo-400/40 space-y-1.5">
            <div className="flex items-center gap-2">
              <span className="text-white/80 text-xs w-14 shrink-0">{t("emailFromLabel")}</span>
              <span className="text-white text-sm bg-indigo-700 rounded-full px-2.5 py-0.5">
                {content.email.from}
              </span>
            </div>
            {content.email.to && (
              <div className="flex items-center gap-2">
                <span className="text-white/80 text-xs w-14 shrink-0">{t("emailToLabel")}</span>
                <span className="text-white text-sm bg-indigo-700 rounded-full px-2.5 py-0.5">
                  {content.email.to}
                </span>
              </div>
            )}
            {content.email.subject && (
              <div className="flex items-center gap-2">
                <span className="text-white/80 text-xs w-14 shrink-0">{t("emailSubjectLabel")}</span>
                <span className="text-white/90 text-sm font-semibold">
                  {content.email.subject}
                </span>
              </div>
            )}
          </div>
          <div className="px-4 py-3 space-y-1">
            {segments.map((seg, idx) => {
              const m = seg.match(/^\[\[NOTE:\s*(.*?)\]\]$/);
              if (!m) {
                return (
                  <p
                    key={idx}
                    className="text-white/90 text-lg leading-relaxed whitespace-pre-wrap inline"
                  >
                    {seg}
                  </p>
                );
              }
              return (
                <span
                  key={idx}
                  className="inline-block ml-2 px-2.5 py-0.5 rounded-lg bg-amber-500/20 border border-amber-400/40 text-amber-200 text-sm italic align-middle"
                >
                  ✎ {m[1]}
                </span>
              );
            })}
          </div>
        </div>
      </div>

      </div>}
    >
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <p className="label-eyebrow">{t("yourEmailLabel")}</p>
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-amber-500/15 border border-amber-500/30 text-amber-200 text-xs font-black uppercase tracking-widest">
            ✍️ {content.word_count}
          </div>
        </div>
        <textarea
          value={answer}
          onChange={(e) => onSelect(answerKey, e.target.value)}
          rows={10}
          placeholder={t("writeYourEmailPlaceholder")}
          aria-label={t("yourEmailLabel")}
          className="w-full p-4 rounded-2xl bg-black/20 border border-white/40 text-white text-lg leading-relaxed placeholder-white/30 focus:outline-none focus:border-indigo-400/60 resize-none"
        />
        <p className="text-white/80 text-xs text-right">{t("wordCount").replace("{count}", String(wordCount))}</p>
      </div>
    </ReferenceSplit>
  );
};
