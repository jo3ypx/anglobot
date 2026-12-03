/**
 * src/components/dashboard/practice/bank/ChoiceItems.tsx
 *
 * Perguntas de escolha do banco do Practice:
 * - ChoiceQuestion: frase com lacuna (ou enunciado), ou diálogo curto com uma
 *   lacuna, falante a falante como no livro, e botões de opção
 *   (gap_multiple_choice, reading_multiple_choice, listening_multiple_choice);
 * - DialogueChoice: diálogo formatado como no livro, com as opções de cada
 *   lacuna dentro da própria fala (dialogue_multiple_choice).
 * A lacuna mostra a opção escolhida; uma opção que começa por apóstrofo cola à
 * palavra anterior.
 */
import React from "react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import {
  isEditable,
  resultFor,
  splitGaps,
  type BankQuestion,
  type DialogueLine,
  type GradeResult,
  type Options,
} from "../../../../lib/practiceBank";
import { renderBold } from "../../../chat/assessment/utils/markdown";
import { ItemFeedback } from "./ItemFeedback";
import { renderGapStem } from "./renderGapStem";

/** Como uma opção se desenha: por escolher, escolhida, certa ou errada. */
type OptionState = "idle" | "selected" | "correct" | "wrong";

/**
 * Estado de uma opção. Só a escolhida deixa de ser "idle"; antes da correcção
 * fica "selected" e, depois, passa a "correct" ou "wrong".
 */
function optionState(letter: string, value: string, result: ReturnType<typeof resultFor>): OptionState {
  if (value !== letter) return "idle";
  if (!result) return "selected";
  return result.given === letter ? (result.correct ? "correct" : "wrong") : "selected";
}

/** Classes de cada estado de uma opção. */
const STATE_CLASSES: Record<OptionState, string> = {
  idle: "bg-white/5 border-white/40 text-white/80 hover:bg-white/10 hover:text-white",
  selected: "bg-indigo-500/30 border-indigo-300/70 text-white",
  correct: "bg-emerald-800 border-emerald-300 text-white",
  wrong: "bg-red-800 border-red-300 text-white",
};

/** Props da `ChoiceQuestion`. */
interface ChoiceQuestionProps {
  /** A pergunta, com o enunciado e as opções. */
  question: BankQuestion;
  /** Letra escolhida; "" enquanto não se escolheu nenhuma. */
  value: string;
  /** Guarda a letra escolhida. */
  onSelect: (value: string) => void;
  /** Correcção do exercício; null antes de ser corrigido. */
  grade: GradeResult | null;
}

/**
 * Uma pergunta de escolha múltipla: o enunciado (com a opção escolhida dentro
 * da lacuna, quando o enunciado tem uma) e os botões das opções. Depois da
 * correcção, as opções deixam de responder e mostram o resultado.
 */
export const ChoiceQuestion: React.FC<ChoiceQuestionProps> = ({ question, value, onSelect, grade }) => {
  /** Opções da pergunta, por letra. */
  const options = question.options ?? {};
  /** A pergunta ainda aceita resposta. */
  const editable = isEditable(question.number, grade);
  /** Resultado desta pergunta; null enquanto não foi corrigida. */
  const result = resultFor(question.number, grade);
  /** Enunciado da pergunta. */
  const stem = question.stem ?? "";
  /** Texto da opção escolhida, para o mostrar dentro da lacuna. */
  const fill = value ? options[value] : undefined;

  return (
    <fieldset className="space-y-2 rounded-2xl border border-white/10 bg-black/20 p-4">
      <legend className="sr-only">{question.number}</legend>
      {question.dialogue ? (
        <div lang="en" className="flex gap-2 text-lg font-medium leading-relaxed text-white">
          <span className="font-black text-indigo-200">{question.number}.</span>
          <div className="space-y-1">
            {question.dialogue.map((line, index) => (
              <p key={index}>
                <span className="mr-2 font-black text-indigo-200">{line.speaker}</span>
                {renderGapStem(line.text, { [question.number]: fill })}
              </p>
            ))}
          </div>
        </div>
      ) : (
        <p lang="en" className="text-lg font-medium leading-relaxed text-white">
          <span className="mr-2 font-black text-indigo-200">{question.number}.</span>
          {stem.includes("[[") ? renderGapStem(stem, { [question.number]: fill }) : renderBold(stem)}
        </p>
      )}
      <div className="space-y-2">
        {Object.entries(options).map(([letter, text]) => {
          const state = optionState(letter, value, result);
          return (
            <button
              key={letter}
              type="button"
              lang="en"
              aria-pressed={value === letter}
              disabled={!editable}
              onClick={() => onSelect(letter)}
              className={`flex min-h-11 w-full items-center gap-3 rounded-xl border px-4 py-2 text-left text-lg font-medium transition-colors disabled:cursor-default ${STATE_CLASSES[state]}`}
            >
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border-2 border-current text-xs font-black">
                {letter}
              </span>{" "}
              {text}
            </button>
          );
        })}
      </div>
      <ItemFeedback result={result} options={options} />
    </fieldset>
  );
};

/** Props da `ExampleChoice`. */
interface ExampleChoiceProps {
  /** Enunciado do exemplo. */
  stem: string;
  /** Opções do exemplo, por letra. */
  options: Options;
  /** Letra da opção certa, já destacada. */
  answer: string;
}

/** Exemplo já resolvido de uma pergunta de escolha (não conta como pergunta). */
export const ExampleChoice: React.FC<ExampleChoiceProps> = ({ stem, options, answer }) => {
  const { t } = useTranslation();
  return (
    <div className="space-y-2 rounded-2xl border border-dashed border-indigo-300/60 bg-indigo-500/10 p-4">
      <p className="text-xs font-black uppercase tracking-widest text-amber-200">{t("practiceExample")}</p>
      <p lang="en" className="text-lg font-medium leading-relaxed text-white">
        {stem.includes("[[") ? renderGapStem(stem, { 0: options[answer] }) : renderBold(stem)}
      </p>
      <ul className="space-y-1" lang="en">
        {Object.entries(options).map(([letter, text]) => (
          <li
            key={letter}
            className={`flex items-center gap-3 rounded-xl px-4 py-2 text-base ${
              letter === answer ? "bg-indigo-700 text-white" : "text-white/80"
            }`}
          >
            <span className="font-black">{letter}</span>
            {text}
          </li>
        ))}
      </ul>
    </div>
  );
};

/** Props da `DialogueChoice`. */
interface DialogueChoiceProps {
  /** Falas da conversa, pela ordem em que são ditas. */
  lines: DialogueLine[];
  /** Exemplo já resolvido, quando o exercício traz um. */
  example: { options?: Options; answer?: string } | null | undefined;
  /** Perguntas do exercício, procuradas pelo número da lacuna. */
  questions: BankQuestion[];
  /** Respostas dadas até agora, por número de pergunta. */
  answers: Record<string, string>;
  /** Guarda a letra escolhida na pergunta indicada. */
  onSelect: (number: number, value: string) => void;
  /** Correcção do exercício; null antes de ser corrigido. */
  grade: GradeResult | null;
}

/**
 * Uma conversa com lacunas de escolha múltipla dentro das falas: cada lacuna
 * abre as suas opções no lugar onde está.
 */
export const DialogueChoice: React.FC<DialogueChoiceProps> = ({ lines, example, questions, answers, onSelect, grade }) => {
  /** Perguntas indexadas pelo seu número, para as encontrar por lacuna. */
  const byNumber = new Map(questions.map((q) => [q.number, q]));

  return (
    <div className="space-y-4 rounded-2xl border border-white/10 bg-black/20 p-4" lang="en">
      {lines.map((line, lineIndex) => (
        <div key={lineIndex} className="grid gap-x-4 sm:grid-cols-[7rem_minmax(0,1fr)]">
          <p className="font-black text-indigo-200">{line.speaker}</p>
          <div className="text-lg leading-loose text-white">
            {splitGaps(line.text).map((part, index) => {
              if (typeof part === "string") return <React.Fragment key={index}>{renderBold(part)}</React.Fragment>;
              if (part === 0 && example?.options && example.answer) {
                return (
                  <span key={index} className="mx-1 rounded bg-indigo-700 px-2 py-0.5 font-bold text-white">
                    {example.options[example.answer]}
                  </span>
                );
              }
              const question = byNumber.get(part);
              if (!question?.options) return null;
              const value = answers[String(part)] ?? "";
              const result = resultFor(part, grade);
              const editable = isEditable(part, grade);
              return (
                <span key={index} className="mx-1 inline-block align-middle">
                  <span className="inline-flex flex-wrap items-center gap-1" role="group" aria-label={String(part)}>
                    <span className="gap-number" aria-hidden="true">{part}</span>
                    {Object.entries(question.options).map(([letter, text]) => {
                      const state = optionState(letter, value, result);
                      return (
                        <button
                          key={letter}
                          type="button"
                          aria-pressed={value === letter}
                          disabled={!editable}
                          onClick={() => onSelect(part, letter)}
                          className={`min-h-11 rounded-lg border px-3 text-base font-medium transition-colors disabled:cursor-default ${STATE_CLASSES[state]}`}
                        >
                          {text}
                        </button>
                      );
                    })}
                  </span>
                </span>
              );
            })}
          </div>
          {splitGaps(line.text)
            .filter((part): part is number => typeof part === "number" && byNumber.has(part))
            .map((number) => {
              const result = resultFor(number, grade);
              return result ? (
                <div key={number} className="sm:col-start-2">
                  {/* Sem o número da lacuna: ele já está na própria lacuna, e
                      aqui aparecia como linha solta por cima da correcção. A
                      correcção identifica-se pela resposta do aluno. */}
                  <ItemFeedback
                    result={result}
                    options={byNumber.get(number)?.options}
                    answerLabel={result.given || undefined}
                  />
                </div>
              ) : null;
            })}
        </div>
      ))}
    </div>
  );
};
