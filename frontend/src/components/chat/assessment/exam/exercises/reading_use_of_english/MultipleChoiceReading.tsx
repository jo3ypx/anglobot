// src/components/chat/assessment/exam/exercises/reading_use_of_english/MultipleChoiceReading.tsx
//
// Reading do exame com um texto e perguntas de escolha múltipla. O texto pode
// ter uma imagem inicial ([[IMAGE:ficheiro]]) e marcadores de linha
// ([[LINE:N]]).

import React from "react";
import { API_BASE_URL, EXAM_MEDIA_PATH } from "../../../../../../lib/api";
import { renderBold } from "../../../utils/markdown";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { ReferenceSplit } from "../../../shared/ui/ReferenceSplit";
import type { ExamExerciseViewProps } from "../../exerciseProps";

// Converte o texto da passagem em nós React: cada [[LINE:N]] começa uma linha
// nova com um marcador "N" (as perguntas referem-se a essas linhas), e o resto
// passa por renderBold. `lineTitle` é o texto do title de cada marcador, com
// "{number}" no lugar do número.
function renderPassageText(text: string, lineTitle: string): React.ReactNode {
  const parts = text.split(/(\[\[LINE:\d+\]\])/g);
  const nodes: React.ReactNode[] = [];
  parts.forEach((part, i) => {
    const lineMatch = part.match(/^\[\[LINE:(\d+)\]\]$/);
    if (lineMatch) {
      // Quebra de linha antes do marcador — excepto se for o primeiríssimo
      // token do texto (não faz sentido uma linha em branco no topo).
      if (i > 0) nodes.push(<br key={`br-${i}`} />);
      nodes.push(
        <span
          key={i}
          className="inline-flex items-center justify-center align-middle mr-2 w-6 h-5 rounded bg-indigo-500/20 border border-indigo-400/40 text-indigo-200 text-xs font-black"
          title={lineTitle.replace("{number}", lineMatch[1])}
        >
          {lineMatch[1]}
        </span>,
      );
    } else {
      nodes.push(<React.Fragment key={i}>{renderBold(part)}</React.Fragment>);
    }
  });
  return nodes;
}

/**
 * Desenha o texto da passagem ao lado das perguntas (ReferenceSplit), com a
 * imagem inicial e os marcadores de linha já interpretados.
 */
export const MultipleChoiceReading: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  const content = exercise.content as {
    title: string;
    subtitle?: string;
    text: string;
    questions: Array<{
      number: number;
      stem: string;
      options: Record<string, string>;
      answer: string;
    }>;
  };

  return (
    <ReferenceSplit
      referenceLabel={t("readingTextView")}
      mainLabel={t("questionsView")}
      reference={<>
      {/* Cartão do texto. */}
      <div className="p-5 rounded-2xl bg-black/20 border border-white/10">
        {content.title && (
          <h2 className="exercise-heading">
            {content.title}
          </h2>
        )}
        {content.subtitle && (
          <p className="exercise-italic-note">
            {renderBold(content.subtitle)}
          </p>
        )}
        {/* Com um [[IMAGE:ficheiro]] no início do texto, a imagem fica ao
            lado do texto e com a mesma altura. */}
        {(() => {
          const leadingImageMatch = content.text
            .trimStart()
            .match(/^\[\[IMAGE:([^\]]+)\]\]/);
          if (leadingImageMatch) {
            const imageFile = leadingImageMatch[1].trim();
            const remainingText = content.text
              .trimStart()
              .slice(leadingImageMatch[0].length);
            // A fotografia presa ao topo e inteira: esticada à altura do texto,
            // uma fotografia larga virava uma tira alta e estreita com o motivo
            // cortado.
            return (
              <div className="flex items-start gap-5">
                <img
                  // O marcador já traz o caminho relativo a EXAM_MEDIA_PATH.
                  src={`${API_BASE_URL}${EXAM_MEDIA_PATH}/${imageFile}`}
                  alt={content.title || t("readingPassageIllustrationAlt")}
                  className="w-48 max-h-72 shrink-0 self-start rounded-xl border border-white/10 object-contain"
                />
                <p className="flex-1 text-white/90 text-lg leading-relaxed whitespace-pre-wrap text-left">
                  {renderPassageText(remainingText, t("lineNumberTitle"))}
                </p>
              </div>
            );
          }
          return (
            <p className="text-white/90 text-lg leading-relaxed whitespace-pre-wrap text-left">
              {renderPassageText(content.text, t("lineNumberTitle"))}
            </p>
          );
        })()}
      </div>
      </>}
    >
      <div className="space-y-4">
        {(content.questions ?? []).map((q) => {
          // Chave da resposta: "{exercise_number}-{número da pergunta}".
          const qKey = `${exercise.exercise_number}-${q.number}`;
          return (
            <div
              key={q.number}
              className="exercise-block p-4 space-y-3"
            >
              <p className="text-white/90 text-lg leading-relaxed font-medium">
                <span className="text-indigo-300 font-black mr-2">
                  {q.number}.
                </span>
                {renderBold(q.stem)}
              </p>
              <div className="grid grid-cols-1 gap-2">
                {Object.entries(q.options).map(([key, text]) => (
                  <button
                    key={key}
                    onClick={() => onSelect(qKey, key)}
                    className={`px-4 py-3 rounded-xl border text-lg transition-all active:scale-95 text-left flex items-center gap-2 ${
                      answers[qKey] === key
                        ? "bg-indigo-500/30 border-indigo-400/60 text-white"
                        : "bg-white/5 border-white/40 text-white/80 hover:text-white hover:border-white/40"
                    }`}
                  >
                    <span className="font-black text-indigo-300 shrink-0">
                      {key}
                    </span>
                    <span>{text}</span>
                  </button>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </ReferenceSplit>
  );
};
