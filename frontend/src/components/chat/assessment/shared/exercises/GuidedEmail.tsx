// src/components/chat/assessment/shared/exercises/GuidedEmail.tsx
//
// Writing com tarefa guiada (exame e Progress Check): mostra o email ou
// anúncio de origem (`source`), quando existe, a tarefa com as notas de apoio
// (`notes`, opcionais) e a caixa de resposta com o limite de palavras e a
// contagem actual.
//
// Serve seis exercise_type, e só dois pedem um email — o guided_email e a
// resposta a uma mensagem recebida, que traz source.type "email". Os outros
// pedem um perfil, um artigo, uma carta, um texto de opinião ou um parágrafo,
// e a fixture não declara qual: daí o rótulo genérico da caixa de resposta
// fora desses dois casos.

import { renderBold } from "../../utils/markdown";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";
import { EmailWindow } from "./EmailWindow";
import { ReferenceSplit } from "../ui/ReferenceSplit";
import type { ExamExerciseViewProps } from "../../exam/exerciseProps";

/**
 * Desenha o email de origem, o contexto, a tarefa e as notas de um lado
 * (ReferenceSplit) e a caixa de resposta do outro, com a contagem de palavras.
 */
export const GuidedEmail: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  const content = exercise.content as {
    context: string; task: string; word_count: string;
    notes: string[] | null;
    source: { type: string; from: string; to: string; text: string } | null;
  };
  const answerKey = `${exercise.exercise_number}-answer`;
  const answer = answers[answerKey] ?? "";
  const wordCount = answer.trim().split(/\s+/).filter(Boolean).length;
  const isEmail = exercise.exercise_type === "guided_email" || content.source?.type === "email";
  const answerLabel = isEmail ? t("yourEmailLabel") : t("writingAnswerLabel");
  const answerPlaceholder = isEmail ? t("writeYourEmailPlaceholder") : t("writeYourAnswerPlaceholder");

  return (
    <ReferenceSplit
      referenceLabel={t("writingTaskView")}
      mainLabel={t("writingAnswerView")}
      reference={<div className="space-y-6">
      {/* Email ou anúncio de origem, independente da tarefa. */}
      {content.source && <EmailWindow from={content.source.from} text={content.source.text} />}

      {/* Tarefa, com as notas de apoio por baixo quando existem. */}
      {content.task && (
        <div className="exercise-block p-5 space-y-3">
          <p className="text-white/90 text-lg leading-relaxed">{renderBold(content.task)}</p>
          {content.notes && (
            <ul className="space-y-1.5 pl-1">
              {content.notes.map((note, i) => (
                <li key={i} className="flex items-start gap-2 text-white/80 text-base">
                  <span className="text-indigo-300 mt-1">•</span>
                  {renderBold(note)}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      </div>}
    >
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <p className="label-eyebrow">{answerLabel}</p>
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-amber-500/15 border border-amber-500/30 text-amber-200 text-xs font-black uppercase tracking-widest">
            ✍️ {content.word_count}
          </div>
        </div>
        <textarea
          value={answer}
          onChange={(e) => onSelect(answerKey, e.target.value)}
          placeholder={answerPlaceholder}
          aria-label={answerLabel}
          rows={8}
          className="form-textarea"
        />
        <p className="text-indigo-300 text-sm font-bold text-right">{t("wordCount").replace("{count}", String(wordCount))}</p>
      </div>
    </ReferenceSplit>
  );
};
