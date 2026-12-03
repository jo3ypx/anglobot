/**
 * src/components/dashboard/practice/bank/ExcerptOrderItem.tsx
 *
 * Exercício do tipo excerpt_order: os excertos de uma explicação ou as falas
 * de uma conversa, pela ordem impressa no livro, e a posição que cada um leva
 * na ordem certa.
 *
 * A posição escolhe-se por botões numerados, como as letras do MatchingGrid, e
 * não por arrastar: arrastar não passa o critério AAA no telemóvel nem com
 * teclado. Uma posição já usada noutro excerto fica riscada e bloqueada, como
 * as palavras da WordBox. O excerto que o livro já dá numerado (`given`) mostra
 * a sua posição e não é pergunta.
 *
 * Os excertos nunca são embaralhados: ficam pela ordem do livro, para o aluno
 * poder seguir a página. No fim, o texto aparece pela ordem certa, que é o que
 * o "Listen and check" do livro dá. Quando os excertos são as falas de uma
 * conversa, o livro imprime-as sem falante (a alternância diria metade da
 * ordem): os falantes só chegam com a correcção final (`speakers`) e a conversa
 * aparece então fala a fala, com quem diz cada uma.
 */
import React from "react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import { isEditable, resultFor } from "../../../../lib/practiceBank";
import { plainText, renderBold } from "../../../chat/assessment/utils/markdown";
import { ItemFeedback } from "./ItemFeedback";
import type { BankItemsProps } from "./itemProps";

/** Letra de referência de um excerto, pela ordem impressa (a, b, c, …). */
const letterFor = (index: number): string => String.fromCharCode(97 + index);

/**
 * Desenha os excertos pela ordem impressa, cada um com os botões das posições
 * ainda livres. Depois da correcção mostra o texto pela ordem certa.
 */
export const ExcerptOrderItem: React.FC<BankItemsProps> = ({ content, answers, onAnswer, grade }) => {
  const { t } = useTranslation();
  /** Excertos a ordenar, pela ordem em que o livro os imprime. */
  const excerpts = content.excerpts ?? [];
  /** Excerto que já vem colocado; null quando o exercício não dá nenhum. */
  const given = content.given ?? null;
  /** As posições possíveis, de "1" até ao número de excertos. */
  const positions = excerpts.map((_, index) => String(index + 1));

  /** Posições já ocupadas: as escolhidas pelo aluno e a do excerto dado. */
  const takenBy = new Map<string, number>();
  if (given) takenBy.set(String(given.position), given.number);
  for (const excerpt of excerpts) {
    const chosen = answers[String(excerpt.number)];
    if (chosen) takenBy.set(chosen, excerpt.number);
  }

  const positionButton = (excerptNumber: number, position: string, editable: boolean) => {
    const result = resultFor(excerptNumber, grade);
    const chosen = answers[String(excerptNumber)] === position;
    const takenElsewhere = takenBy.get(position) !== undefined && takenBy.get(position) !== excerptNumber;
    const style = chosen
      ? result
        ? result.correct
          ? "border-emerald-300 bg-emerald-800 text-white"
          : "border-red-300 bg-red-800 text-white"
        : "border-indigo-200 bg-indigo-700 text-white"
      : takenElsewhere
        ? "border-white/40 text-white/80 line-through"
        : "border-white/40 bg-white/5 text-white/80 hover:bg-white/10";
    return (
      <button
        key={position}
        type="button"
        aria-pressed={chosen}
        disabled={!editable || (takenElsewhere && !chosen)}
        onClick={() => onAnswer(excerptNumber, position)}
        className={`min-h-11 w-12 rounded-lg border text-base font-black transition-colors disabled:cursor-default ${style}`}
      >
        {position}
      </button>
    );
  };

  const ordered = [...excerpts].sort((left, right) => {
    const at = (number: number) => {
      if (given && given.number === number) return given.position;
      const result = resultFor(number, grade);
      return Number(result?.correct_answer ?? 0);
    };
    return at(left.number) - at(right.number);
  });
  const speakers = grade?.final ? grade.speakers ?? null : null;
  // O bloco do fim repete a ordem certa. Com os falantes (`speakers`), traz
  // alguma coisa nova — quem diz cada fala esteve escondido durante o
  // exercício — e aparece sempre. Sem eles, é só a repetição do que o aluno
  // acabou de ordenar: só aparece a quem não acertou tudo à primeira.
  const missed =
    grade?.attempt === "retry" ||
    ordered.some((excerpt) => resultFor(excerpt.number, grade)?.correct === false);
  const showOrdered = grade?.final === true && (speakers !== null || missed) && ordered.every((excerpt) => {
    if (given && given.number === excerpt.number) return true;
    return resultFor(excerpt.number, grade)?.correct_answer != null;
  });

  return (
    <div className="space-y-4 rounded-2xl border border-white/10 bg-black/20 p-4">
      <p className="text-xs font-black uppercase tracking-widest text-white/80">{t("practiceExcerptOrder")}</p>

      <ul className="space-y-3">
        {excerpts.map((excerpt, index) => {
          const isGiven = given?.number === excerpt.number;
          const editable = !isGiven && isEditable(excerpt.number, grade);
          return (
            <li key={excerpt.number} className="border-t border-white/10 pt-3 first:border-t-0 first:pt-0">
              <div
                role="group"
                aria-label={`${letterFor(index)}. ${plainText(excerpt.text)}`}
                className="flex flex-col gap-2 lg:flex-row lg:items-start lg:justify-between lg:gap-4"
              >
                <span className="flex gap-2.5 text-lg leading-relaxed text-white/90">
                  <span className="shrink-0 font-black text-indigo-200">{letterFor(index)}</span>
                  <span lang="en">{renderBold(excerpt.text)}</span>
                </span>
                {isGiven ? (
                  <span className="flex shrink-0 items-center gap-2.5">
                    <span className="text-xs font-black uppercase tracking-widest text-amber-200">
                      {t("practiceExample")}
                    </span>
                    <span
                      aria-label={t("practiceExcerptGiven").replace("{position}", String(given.position))}
                      className="flex min-h-11 w-12 items-center justify-center rounded-lg border border-dashed border-indigo-200/70 bg-indigo-500/20 text-base font-black text-indigo-100"
                    >
                      {given.position}
                    </span>
                  </span>
                ) : (
                  <span className="flex shrink-0 flex-wrap gap-2">
                    {positions.map((position) => positionButton(excerpt.number, position, editable))}
                  </span>
                )}
              </div>
              {!isGiven && <ItemFeedback result={resultFor(excerpt.number, grade)} />}
            </li>
          );
        })}
      </ul>

      {showOrdered && (
        <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
          <p className="mb-2 text-xs font-black uppercase tracking-widest text-white/80">
            {speakers ? t("practiceConversationOrderFinal") : t("practiceExcerptOrderFinal")}
          </p>
          {speakers ? (
            <dl lang="en" className="space-y-2">
              {ordered.map((excerpt) => (
                <div key={excerpt.number} className="grid gap-x-4 sm:grid-cols-[3.5rem_minmax(0,1fr)]">
                  <dt className="font-black text-indigo-200">{speakers[String(excerpt.number)]}</dt>
                  <dd className="m-0 text-lg leading-relaxed text-white/90">{renderBold(excerpt.text)}</dd>
                </div>
              ))}
            </dl>
          ) : (
            <ol lang="en" className="list-decimal space-y-1 pl-6">
              {ordered.map((excerpt) => (
                <li key={excerpt.number} className="text-lg leading-relaxed text-white/90">
                  {renderBold(excerpt.text)}
                </li>
              ))}
            </ol>
          )}
        </div>
      )}
    </div>
  );
};
