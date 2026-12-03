/**
 * src/components/dashboard/practice/bank/MatchingGrid.tsx
 *
 * Parte de correspondência de um listening ou reading do banco: as terminações
 * aparecem uma vez e cada item tem só os botões das letras, como o "match 1–3
 * with a–c" do livro. Usada quando todas as perguntas da parte têm as mesmas
 * opções — assim não se repetem as frases longas em cada pergunta, e pelo tipo
 * matching.
 *
 * Com `eachOnce` ("Use each … once"), cada letra serve um só item, como a
 * palavra de uma caixa: a do exemplo e as já escolhidas noutros itens ficam
 * riscadas e indisponíveis, e tocar outra vez na letra escolhida larga-a.
 * Com `exchange`, cada item e a sua opção são uma troca de falas: no fim do
 * exercício, cada item mostra por baixo a troca em A/B.
 */
import React from "react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import { isEditable, resultFor, type BankQuestion, type GradeResult, type Options } from "../../../../lib/practiceBank";
import { ItemFeedback } from "./ItemFeedback";
import { plainText, renderBold } from "../../../chat/assessment/utils/markdown";

/** Props do `MatchingGrid`. */
interface MatchingGridProps {
  /** Opções a associar, por letra. */
  options: Options;
  /** Item já resolvido que serve de exemplo; null quando não há. */
  example: { stem: string; answer: string } | null;
  /** Itens a associar. */
  questions: BankQuestion[];
  /** Letra escolhida para cada item, por número de item. */
  answers: Record<string, string>;
  /** Guarda a letra escolhida no item indicado. */
  onSelect: (number: number, value: string) => void;
  /** Correcção do exercício; null antes de ser corrigido. */
  grade: GradeResult | null;
  /** Cada letra serve um só item (o exemplo incluído). */
  eachOnce?: boolean;
  /** Cada item e a sua opção são uma troca de falas, mostrada em A/B no fim. */
  exchange?: boolean;
}

/**
 * Desenha um item por linha, cada um com os botões das letras. Com `eachOnce`,
 * uma letra usada noutro item fica indisponível.
 *
 * A fila das letras passa à linha seguinte quando não cabe: os botões têm
 * largura fixa e, num exercício com dez opções em janela estreita, a fila é
 * mais larga do que a caixa — em especial a do exemplo, que ainda leva o
 * recuo da moldura a tracejado.
 */
export const MatchingGrid: React.FC<MatchingGridProps> = ({
  options,
  example,
  questions,
  answers,
  onSelect,
  grade,
  eachOnce = false,
  exchange = false,
}) => {
  const { t } = useTranslation();

  // Letra já usada: a do exemplo ou a escolhida noutro item (só com eachOnce).
  const takenElsewhere = (letter: string, number: number | null) =>
    eachOnce &&
    (letter === example?.answer || questions.some((q) => q.number !== number && (answers[String(q.number)] ?? "") === letter));

  const letterButton = (number: number, letter: string, value: string, disabled: boolean) => {
    const result = resultFor(number, grade);
    const chosen = value === letter;
    const taken = !chosen && takenElsewhere(letter, number);
    const style = chosen
      ? result
        ? result.correct
          ? "border-emerald-300 bg-emerald-800 text-white"
          : "border-red-300 bg-red-800 text-white"
        : "border-indigo-200 bg-indigo-700 text-white"
      : taken
        ? "border-white/40 text-white/80 line-through"
        : "border-white/40 bg-white/5 text-white/80 hover:bg-white/10";
    return (
      <button
        key={letter}
        type="button"
        aria-pressed={chosen}
        disabled={disabled || taken}
        onClick={() => onSelect(number, eachOnce && chosen ? "" : letter)}
        className={`min-h-11 w-12 rounded-lg border text-base font-black transition-colors disabled:cursor-default ${style}`}
      >
        {letter}
      </button>
    );
  };

  // Letra certa de um item no fim (a da chave, que vem em correct_answer).
  const pairAnswer = (number: number) => resultFor(number, grade)?.correct_answer ?? null;

  return (
    <div className="space-y-4 rounded-2xl border border-white/10 bg-black/20 p-4">
      {/* A caixa acompanha o que tem dentro: com opções longas (os resumos de
          um matching) ocupa a linha toda, mas com opções de uma palavra
          (True/False) deixa de ser uma faixa vazia de ponta a ponta. */}
      <ul lang="en" className="w-fit max-w-full space-y-2 rounded-xl border border-white/10 bg-white/5 p-3">
        {Object.entries(options).map(([letter, text]) => (
          <li key={letter} className="flex gap-3 text-lg leading-relaxed text-white/90">
            <span className="shrink-0 font-black text-indigo-200">{letter}</span>
            <span className={takenElsewhere(letter, null) ? "line-through" : undefined}>{renderBold(text)}</span>
          </li>
        ))}
      </ul>

      {example && (
        <div className="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-xl border border-dashed border-indigo-300/60 bg-indigo-500/10 px-3 py-2">
          <span className="flex items-baseline gap-2">
            <span className="text-xs font-black uppercase tracking-widest text-amber-200">{t("practiceExample")}</span>
            <span lang="en" className="text-lg font-bold text-white">{renderBold(example.stem)}</span>
          </span>
          <span className="flex flex-wrap gap-2">
            {Object.keys(options).map((letter) => (
              <span
                key={letter}
                aria-hidden="true"
                className={`flex min-h-11 w-12 items-center justify-center rounded-lg border text-base font-black ${
                  letter === example.answer ? "border-indigo-200 bg-indigo-700 text-white" : "border-white/40 text-white/80"
                }`}
              >
                {letter}
              </span>
            ))}
          </span>
          <span className="sr-only" lang="en">{`${plainText(example.stem)} ${options[example.answer]}`}</span>
        </div>
      )}

      {questions.map((question) => {
        const value = answers[String(question.number)] ?? "";
        const disabled = !isEditable(question.number, grade);
        return (
          <div key={question.number} className="space-y-1">
            {/* A frase, a opção escolhida e as letras na mesma linha, por esta
                ordem: com os botões encostados à direita, uma frase curta
                deixava meio ecrã vazio entre as duas pontas. */}
            <div role="group" aria-label={question.stem ? plainText(question.stem) : String(question.number)} className="flex flex-wrap items-center gap-x-3 gap-y-2">
              <span className="flex items-baseline gap-2">
                <span className="font-black text-indigo-200">{question.number}</span>
                <span lang="en" className="text-lg font-bold text-white">{renderBold(question.stem ?? "")}</span>
              </span>
              {/* A opção escolhida entra na frase, como o livro a lê. Sem isto,
                  o aluno tinha a letra carregada e a frase por acabar, e ia à
                  caixa de cima procurar o que tinha escolhido. */}
              {value && options[value] && (
                <span lang="en" className="rounded-lg bg-indigo-700 px-2 py-0.5 text-lg font-bold text-white">
                  {renderBold(options[value])}
                </span>
              )}
              <span className="flex flex-wrap gap-2">
                {Object.keys(options).map((letter) => letterButton(question.number, letter, value, disabled))}
              </span>
            </div>
            <ItemFeedback result={resultFor(question.number, grade)} options={options} />
            {exchange && grade?.final && pairAnswer(question.number) && (
              <dl lang="en" className="ml-6 space-y-1 rounded-xl border border-white/10 bg-white/5 px-3 py-2">
                <div className="grid grid-cols-[1.5rem_minmax(0,1fr)] gap-x-2">
                  <dt className="font-black text-indigo-200">A</dt>
                  <dd className="m-0 text-white/90">{renderBold(question.stem ?? "")}</dd>
                </div>
                <div className="grid grid-cols-[1.5rem_minmax(0,1fr)] gap-x-2">
                  <dt className="font-black text-indigo-200">B</dt>
                  <dd className="m-0 text-white/90">{renderBold(options[pairAnswer(question.number) as string] ?? "")}</dd>
                </div>
              </dl>
            )}
          </div>
        );
      })}
    </div>
  );
};
