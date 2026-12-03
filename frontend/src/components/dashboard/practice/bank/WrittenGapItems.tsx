/**
 * src/components/dashboard/practice/bank/WrittenGapItems.tsx
 *
 * Exercícios do banco do Practice em que o aluno escreve na lacuna, com as
 * peças do exame: a lacuna embutida (InlineGapInput) e o marcador
 * da palavra-chave (KeywordBadge) de components/chat/assessment/shared/ui.
 * Do Practice vem o que é comum ao banco: correcção por item (ItemFeedback),
 * as duas tentativas (isEditable) e o texto do tamanho do resto do bloco.
 *
 * - KeyWordTransformationItems: frase original, palavra-chave e frase-modelo
 *   com a lacuna; por baixo, as palavras escritas contra o limite (3–8),
 *   contadas como o Cambridge as conta (countExamWords: as contraídas valem
 *   duas). O aviso no ecrã e a correcção do servidor dizem o mesmo: uma
 *   resposta fora do limite vale zero, como no exame a sério;
 * - WordFormationItem: o texto com título, cada lacuna com o número e a
 *   palavra-base em maiúsculas, o exemplo resolvido no sítio; a correcção de
 *   cada lacuna fica numa lista por baixo do texto, para não partir as frases;
 * - GappedSentencesItems: três frases por item com a mesma lacuna; o aluno
 *   escreve na primeira e a palavra aparece nas outras duas;
 * - WrittenGapSentences: frases com uma lacuna a escrever, num só cartão (a
 *   parte escrita de um listening: "complete the sentences with a word or
 *   short phrase").
 */
import React from "react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import {
  countExamWords,
  isEditable,
  resultFor,
  splitBaseGaps,
  splitGaps,
  type BankQuestion,
  type GradeResult,
} from "../../../../lib/practiceBank";
import { renderBold } from "../../../chat/assessment/utils/markdown";
import { InlineGapInput } from "../../../chat/assessment/shared/ui/InlineGapInput";
import { KeywordBadge } from "../../../chat/assessment/shared/ui/KeywordBadge";
import { ItemFeedback } from "./ItemFeedback";
import type { BankItemsProps } from "./itemProps";

/** Estado da lacuna depois da correcção (null antes). */
function gapState(number: number, grade: GradeResult | null): "correct" | "wrong" | null {
  const result = resultFor(number, grade);
  if (!result) return null;
  return result.correct ? "correct" : "wrong";
}

/** A lacuna, tal como vem escrita na frase-modelo do servidor. */
const TEMPLATE_GAP = "...........";

/**
 * Frase original, palavra-chave e frase-modelo com um campo no lugar da
 * lacuna, dentro do limite de palavras que o exercício define.
 */
export const KeyWordTransformationItems: React.FC<BankItemsProps> = ({ content, answers, onAnswer, grade }) => {
  const { t } = useTranslation();
  /** Mínimo e máximo de palavras aceites na resposta. */
  const [min, max] = content.word_limits ?? [3, 8];

  return (
    <div className="space-y-4">
      {content.questions.map((question) => {
        const value = answers[String(question.number)] ?? "";
        const [before, after = ""] = (question.template ?? "").split(TEMPLATE_GAP);
        const words = countExamWords(value);
        const outside = words > 0 && (words < min || words > max);
        const counterId = `kwt-count-${question.number}`;
        return (
          <div key={question.number} className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-4">
            <p lang="en" className="text-lg leading-relaxed text-white">
              <span className="mr-2 font-black text-indigo-200">{question.number}.</span>
              {renderBold(question.sentence ?? "")}
            </p>
            {question.keyword && <KeywordBadge keyword={question.keyword} />}
            <p lang="en" className="text-lg leading-loose text-white/90">
              {renderBold(before)}
              <InlineGapInput
                value={value}
                disabled={!isEditable(question.number, grade)}
                onChange={(next) => onAnswer(question.number, next)}
                ariaLabel={t("answerForQuestion").replace("{number}", String(question.number))}
                result={gapState(question.number, grade)}
                minWidth="min-w-[14rem]"
              />
              {renderBold(after)}
            </p>
            <p id={counterId} className={`text-sm font-bold ${outside ? "text-amber-200" : "text-white/80"}`} aria-live="polite">
              {t("practiceWordRange")
                .replace("{count}", String(words))
                .replace("{min}", String(min))
                .replace("{max}", String(max))}
              {outside && ` — ${words < min ? t("practiceWordRangeShort") : t("practiceWordRangeLong")}`}
            </p>
            <ItemFeedback result={resultFor(question.number, grade)} />
          </div>
        );
      })}
    </div>
  );
};

/** Texto com lacunas onde se escreve a palavra derivada da palavra-base. */
export const WordFormationItem: React.FC<BankItemsProps> = ({ content, answers, onAnswer, grade }) => {
  const { t } = useTranslation();
  const numbers = new Set(content.questions.map((question) => question.number));
  const paragraphs = (content.text ?? "").split(/\n\s*\n/);

  return (
    <div className="space-y-4">
      <article lang="en" className="space-y-4 rounded-2xl border border-white/10 bg-black/20 p-5">
        {content.title && <h3 className="text-center text-xl font-black text-white">{renderBold(content.title)}</h3>}
        {paragraphs.map((paragraph, paragraphIndex) => (
          <p key={paragraphIndex} className="text-lg leading-loose text-white/90">
            {splitBaseGaps(paragraph).map((part, index) => {
              if (typeof part === "string") return <React.Fragment key={index}>{renderBold(part)}</React.Fragment>;
              if (part.number === 0) {
                // Exemplo resolvido no sítio, com a base, como no livro.
                return (
                  <span key={index} className="mx-1 inline-flex items-baseline gap-1.5">
                    <span className="text-sm font-black text-amber-200">(0)</span>
                    <span className="rounded bg-indigo-700 px-2 py-0.5 font-bold text-white">{content.example?.answer}</span>
                    <span className="text-sm font-black uppercase tracking-wide text-indigo-200">({part.base})</span>
                  </span>
                );
              }
              if (!numbers.has(part.number)) return null;
              return (
                <span key={index} className="mx-1 inline-flex flex-wrap items-baseline gap-1.5">
                  <span className="text-sm font-black text-indigo-200">({part.number})</span>
                  <InlineGapInput
                    value={answers[String(part.number)] ?? ""}
                    disabled={!isEditable(part.number, grade)}
                    onChange={(next) => onAnswer(part.number, next)}
                    ariaLabel={t("answerForQuestionFromWord").replace("{number}", String(part.number)).replace("{word}", part.base)}
                    result={gapState(part.number, grade)}
                  />
                  <span aria-hidden="true" className="text-sm font-black uppercase tracking-wide text-indigo-200">({part.base})</span>
                </span>
              );
            })}
          </p>
        ))}
      </article>
      {grade && (
        <ol className="space-y-2">
          {content.questions.map((question) => (
            <li key={question.number} className="rounded-xl border border-white/10 bg-black/20 px-4 py-2">
              <p className="text-sm font-black text-indigo-200">
                {question.number}. <span lang="en" className="uppercase tracking-wide">{question.base}</span>
              </p>
              <ItemFeedback result={resultFor(question.number, grade)} />
            </li>
          ))}
        </ol>
      )}
    </div>
  );
};

/** Frases soltas com uma lacuna cada, de resposta escrita. */
export const GappedSentencesItems: React.FC<BankItemsProps> = ({ content, answers, onAnswer, grade }) => {
  const { t, lang } = useTranslation();

  return (
    <div className="space-y-4">
      {content.questions.map((question) => {
        const value = answers[String(question.number)] ?? "";
        const state = gapState(question.number, grade);
        const mirror = (key: number) => (
          <span
            key={key}
            className={`mx-1 inline-block min-w-[9rem] border-b-2 px-2 align-baseline font-bold ${
              state === "correct"
                ? "border-emerald-300 bg-emerald-800 text-white"
                : state === "wrong"
                  ? "border-red-300 bg-red-800 text-white"
                  : value
                    ? "border-indigo-300 bg-indigo-500/20 text-indigo-100"
                    : "border-white/60 bg-white/10 text-white"
            }`}
          >
            {value || <span lang={lang} className="sr-only">{t("practiceSameWord")}</span>}
            {value && <span lang={lang} className="sr-only"> ({t("practiceSameWord")})</span>}
          </span>
        );
        return (
          <div key={question.number} className="flex gap-3 rounded-2xl border border-white/10 bg-black/20 p-4">
            <span className="text-lg font-black leading-loose text-indigo-200">{question.number}.</span>
            <div className="min-w-0 flex-1 space-y-2">
              <ul lang="en" className="space-y-2">
                {(question.sentences ?? []).map((sentence, sentenceIndex) => (
                  <li key={sentenceIndex} className="text-lg leading-loose text-white/90">
                    {splitGaps(sentence).map((part, index) => {
                      if (typeof part === "string") return <React.Fragment key={index}>{renderBold(part)}</React.Fragment>;
                      if (sentenceIndex > 0) return mirror(index);
                      return (
                        <InlineGapInput
                          key={index}
                          value={value}
                          disabled={!isEditable(question.number, grade)}
                          onChange={(next) => onAnswer(question.number, next)}
                          ariaLabel={t("practiceGappedSetLabel").replace("{number}", String(question.number))}
                          result={state}
                        />
                      );
                    })}
                  </li>
                ))}
              </ul>
              <ItemFeedback result={resultFor(question.number, grade)} />
            </div>
          </div>
        );
      })}
    </div>
  );
};

/**
 * Lista de frases com lacunas escritas, recebendo as perguntas já prontas em
 * vez do `content` inteiro: serve os tipos que as montam de outra maneira.
 */
export const WrittenGapSentences: React.FC<{
  /** Frases com lacunas a desenhar. */
  questions: BankQuestion[];
  /** Resposta escrita em cada lacuna, por número de pergunta. */
  answers: Record<string, string>;
  /** Guarda a resposta escrita na pergunta indicada. */
  onAnswer: (number: number, value: string) => void;
  /** Correcção do exercício; null antes de ser corrigido. */
  grade: GradeResult | null;
}> = ({ questions, answers, onAnswer, grade }) => {
  const { t } = useTranslation();

  return (
    <div className="space-y-4 rounded-2xl border-2 border-indigo-300/40 bg-black/20 p-4">
      {questions.map((question) => (
        <div key={question.number}>
          <p lang="en" className="text-lg leading-loose text-white/90">
            <span className="mr-2 font-black text-indigo-200">{question.number}.</span>
            {splitGaps(question.stem ?? "").map((part, index) =>
              typeof part === "string" ? (
                <React.Fragment key={index}>{renderBold(part)}</React.Fragment>
              ) : (
                <InlineGapInput
                  key={index}
                  value={answers[String(question.number)] ?? ""}
                  disabled={!isEditable(question.number, grade)}
                  onChange={(next) => onAnswer(question.number, next)}
                  ariaLabel={t("answerForQuestion").replace("{number}", String(question.number))}
                  result={gapState(question.number, grade)}
                />
              ),
            )}
          </p>
          <ItemFeedback result={resultFor(question.number, grade)} />
        </div>
      ))}
    </div>
  );
};
