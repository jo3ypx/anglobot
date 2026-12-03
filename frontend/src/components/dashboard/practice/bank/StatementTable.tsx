/**
 * src/components/dashboard/practice/bank/StatementTable.tsx
 *
 * Exercício statement_choice do banco do Practice: frases soltas com a mesma
 * escolha para todas, numa tabela como a do livro — uma linha por frase e uma
 * coluna por opção (por exemplo, Good e Bad). A escolha faz-se tocando na
 * célula da coluna certa; o exemplo aparece já resolvido.
 *
 * A correcção de cada frase aparece por baixo dela (ItemFeedback). Com duas
 * opções não há nova tentativa: a resposta certa vem logo na 1.ª correcção.
 * A tabela usa a largura que tiver (também ao lado de uma imagem ou de um
 * texto de apoio, em meio ecrã): as colunas das opções são estreitas e fixas e
 * a das frases parte as linhas. Só num ecrã muito estreito desliza na
 * horizontal dentro da sua caixa, sem esconder nenhuma coluna.
 */
import React from "react";
import { Check } from "lucide-react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import { isEditable, resultFor, type BankQuestion, type GradeResult, type Options } from "../../../../lib/practiceBank";
import { ItemFeedback } from "./ItemFeedback";
import { plainText, renderBold } from "../../../chat/assessment/utils/markdown";

/** Props da `StatementTable`. */
interface StatementTableProps {
  /** Título da coluna das frases, como no livro. */
  heading: string;
  /** Colunas da tabela, por letra. */
  options: Options;
  /** Linha já resolvida que serve de exemplo; null quando não há. */
  example: { stem: string; answer: string } | null;
  /** Frases a classificar, uma por linha. */
  questions: BankQuestion[];
  /** Coluna escolhida para cada frase, por número de frase. */
  answers: Record<string, string>;
  /** Guarda a coluna escolhida na frase indicada. */
  onSelect: (number: number, value: string) => void;
  /** Correcção do exercício; null antes de ser corrigido. */
  grade: GradeResult | null;
}

/**
 * Desenha a tabela: uma linha por frase e uma coluna por opção, com uma caixa
 * de visto em cada cruzamento.
 */
export const StatementTable: React.FC<StatementTableProps> = ({
  heading,
  options,
  example,
  questions,
  answers,
  onSelect,
  grade,
}) => {
  const { t } = useTranslation();
  /** Letras das colunas, pela ordem em que vêm. */
  const letters = Object.keys(options);

  const cellButton = (question: BankQuestion, letter: string) => {
    const value = answers[String(question.number)] ?? "";
    const chosen = value === letter;
    const result = resultFor(question.number, grade);
    const style = chosen
      ? result
        ? result.correct
          ? "border-emerald-300 bg-emerald-800 text-white"
          : "border-red-300 bg-red-800 text-white"
        : "border-indigo-200 bg-indigo-700 text-white"
      : "border-white/40 bg-white/5 text-white/80 hover:bg-white/10";
    return (
      <button
        type="button"
        aria-pressed={chosen}
        aria-label={`${options[letter]}: ${plainText(question.stem ?? "")}`}
        disabled={!isEditable(question.number, grade)}
        onClick={() => onSelect(question.number, letter)}
        className={`flex min-h-11 w-full min-w-11 items-center justify-center rounded-lg border transition-colors disabled:cursor-default ${style}`}
      >
        {chosen && <Check size={18} aria-hidden="true" />}
      </button>
    );
  };

  return (
    <div className="custom-scrollbar overflow-x-auto rounded-2xl border border-white/10 bg-black/20">
      <table className="w-full min-w-[18rem] border-collapse text-left">
        <thead>
          <tr className="border-b border-white/15">
            <th scope="col" lang="en" className="p-3 text-base font-black text-white">
              {heading}
            </th>
            {letters.map((letter) => (
              <th key={letter} scope="col" lang="en" className="w-16 p-2 text-center text-base font-black text-indigo-100 sm:w-20">
                {options[letter]}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {example && (
            <tr className="border-b border-white/10 bg-indigo-500/10">
              <th scope="row" className="p-3 align-top font-normal">
                <span className="mr-2 text-xs font-black uppercase tracking-widest text-amber-200">
                  {t("practiceExample")}
                </span>
                <span lang="en" className="text-lg text-white">{renderBold(example.stem)}</span>
              </th>
              {letters.map((letter) => (
                <td key={letter} className="p-2 align-top">
                  <span
                    className={`flex min-h-11 items-center justify-center rounded-lg border ${
                      letter === example.answer
                        ? "border-indigo-200 bg-indigo-700 text-white"
                        : "border-dashed border-white/30"
                    }`}
                  >
                    {letter === example.answer && <Check size={18} aria-hidden="true" />}
                    <span lang="en" className="sr-only">{letter === example.answer ? options[letter] : ""}</span>
                  </span>
                </td>
              ))}
            </tr>
          )}
          {questions.map((question) => (
            <tr key={question.number} className="border-b border-white/10 last:border-b-0">
              <th scope="row" className="p-3 align-top font-normal">
                <span className="flex items-baseline gap-2">
                  <span className="font-black text-indigo-200">{question.number}</span>
                  <span lang="en" className="text-lg text-white">{renderBold(question.stem ?? "")}</span>
                </span>
                <ItemFeedback result={resultFor(question.number, grade)} options={options} />
              </th>
              {letters.map((letter) => (
                <td key={letter} className="p-2 align-top">
                  {cellButton(question, letter)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};
