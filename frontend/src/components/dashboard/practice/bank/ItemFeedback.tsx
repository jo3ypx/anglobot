/**
 * src/components/dashboard/practice/bank/ItemFeedback.tsx
 *
 * Correcção de uma pergunta: certa ou errada, a pista, e a resposta certa só
 * quando o backend a envia (depois da nova tentativa, ou logo se a pergunta
 * não a permite).
 *
 * Uma transformação certa mas fora do limite de palavras vale zero (regra do
 * Cambridge): nesse caso a correcção diz o limite, senão o aluno via a resposta
 * dada como errada sem perceber porquê.
 *
 * Num bloco com várias lacunas, a correcção de cada uma é identificada pela
 * resposta do aluno ("Turki — errada"), não pelo número da lacuna: os números
 * das perguntas já estão no enunciado e repeti-los aqui era ruído.
 */
import React from "react";
import { Check, X } from "lucide-react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import type { ItemResult, Options } from "../../../../lib/practiceBank";
import { renderBold } from "../../../chat/assessment/utils/markdown";

/** Props do `ItemFeedback`. */
interface ItemFeedbackProps {
  /** Resultado da pergunta; sem ele o componente não desenha nada. */
  result?: ItemResult;
  /**
   * Resposta do aluno, quando é preciso dizer a que lacuna pertence esta
   * correcção (um bloco com mais do que uma).
   */
  answerLabel?: string;
  /** Opções da pergunta, para mostrar o texto da resposta certa nos tipos de escolha. */
  options?: Options;
}

/**
 * Diz se a resposta esteve certa e, quando esteve errada, a resposta certa e a
 * pista. Anuncia-se por `aria-live` ao aparecer.
 */
export const ItemFeedback: React.FC<ItemFeedbackProps> = ({ result, options, answerLabel }) => {
  const { t } = useTranslation();
  if (!result) return null;

  /** A resposta certa como se mostra: com o texto da opção nos tipos de escolha. */
  const correctText =
    result.correct_answer === null
      ? null
      : options && options[result.correct_answer]
        ? `${result.correct_answer}. ${options[result.correct_answer]}`
        : result.correct_answer;

  return (
    <div className="mt-2 space-y-1 text-sm" aria-live="polite">
      <p
        className={`flex items-center gap-1.5 font-black uppercase tracking-wider ${
          result.correct ? "text-emerald-200" : "text-red-200"
        }`}
      >
        {result.correct ? <Check size={14} aria-hidden="true" /> : <X size={14} aria-hidden="true" />}
        {answerLabel && (
          <>
            <span lang="en" className="normal-case text-white">
              {answerLabel}
            </span>
            <span aria-hidden="true" className="text-white/40">
              —
            </span>
          </>
        )}
        {result.correct ? t("practiceCorrect") : t("practiceWrong")}
      </p>
      {result.correct && result.other_form && (
        <p className="text-white/90">{t("practiceOtherForm")}</p>
      )}
      {!result.correct && result.word_limit && (
        <p className="text-amber-200">
          {t("practiceOutsideWordLimit")
            .replace("{min}", String(result.word_limit[0]))
            .replace("{max}", String(result.word_limit[1]))}
        </p>
      )}
      {!result.correct && result.clue && (
        <p className="text-white/90">
          <span className="font-bold text-indigo-200">{t("practiceClue")}: </span>
          <span lang="en">{renderBold(result.clue)}</span>
        </p>
      )}
      {!result.correct && correctText && (
        <p className="text-white/90">
          <span className="font-bold text-emerald-200">{t("practiceCorrectAnswer")}: </span>
          <span lang="en">{correctText}</span>
        </p>
      )}
    </div>
  );
};
