/**
 * src/components/chat/assessment/placement/PlacementQuestionCard.tsx
 *
 * Pergunta actual do teste de nivelamento, no mesmo bloco dos exercícios do
 * exame e do Progress Check (o invólucro, o cabeçalho e a largura vêm de
 * ChatInterface.tsx, com ExerciseWithProgress): instrução única, enunciado e
 * botões de opção ou caixa de texto.
 *
 * O enunciado pode ter lacunas [[N]] — a maioria das perguntas tem — e são
 * desenhadas com o renderGapStem do banco do Practice, o mesmo DOM e as mesmas
 * classes, com a opção escolhida a aparecer dentro da lacuna. Sem lacunas, o
 * texto passa por markdown, que é o que os textos de leitura precisam.
 *
 * A competência avaliada (vocabulary, grammar, …) não é mostrada: é informação
 * do motor, não do aluno, e anunciá-la antes da resposta condiciona-a.
 */
import React, { useState } from "react";
import ReactMarkdown from "react-markdown";
import type { PlacementQuestion } from "../../../../types";
import { MARKDOWN_COMPONENTS } from "../../markdownComponents";
import { renderGapStem } from "../../../dashboard/practice/bank/renderGapStem";
import { splitGaps } from "../../../../lib/practiceBank";
import ChatInput from "../../ChatInput";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";

/** Props do `PlacementQuestionCard`. */
interface PlacementQuestionCardProps {
  /** Pergunta a mostrar. */
  question: PlacementQuestion;
  /** Opções da pergunta, [letra, texto], pela ordem em que são mostradas. */
  shuffledOptions: [string, string][];
  /** Chamado com a letra da opção escolhida. */
  onSelectOption: (key: string) => void;
  /** Texto da resposta escrita, quando a pergunta não tem opções. */
  inputText: string;
  /** Chamado a cada alteração da resposta escrita. */
  onInputChange: (value: string) => void;
  /** Envia a resposta escrita. */
  onSend: () => void;
}

/**
 * Desenha a pergunta e, por baixo, os botões das opções ou a caixa de resposta
 * escrita. Numa pergunta com lacunas, a opção escolhida aparece dentro da
 * lacuna enquanto a pergunta seguinte é pedida ao servidor.
 */
export const PlacementQuestionCard: React.FC<PlacementQuestionCardProps> = ({
  question,
  shuffledOptions,
  onSelectOption,
  inputText,
  onInputChange,
  onSend,
}) => {
  const { t } = useTranslation();
  // Opção escolhida, para o aluno a ver dentro da lacuna enquanto a pergunta
  // seguinte é pedida ao servidor.
  const [chosen, setChosen] = useState<string | null>(null);
  /** Números das lacunas do enunciado, pela ordem em que aparecem. */
  const gapNumbers = splitGaps(question.question).filter(
    (part): part is number => typeof part === "number",
  );
  /** O enunciado tem lacunas — a resposta é desenhada dentro delas. */
  const hasGaps = gapNumbers.length > 0;
  /** Texto da opção escolhida, para o mostrar dentro da lacuna. */
  const chosenText = chosen
    ? shuffledOptions.find(([key]) => key === chosen)?.[1]
    : undefined;

  const select = (key: string) => {
    setChosen(key);
    onSelectOption(key);
  };

  return (
    <div className="rounded-3xl border border-white/10 bg-[#1A1C26] p-6 space-y-6">
      <div>
        <span className="indigo-eyebrow-label">{t("placementTaskInstruction")}</span>
        <div className="text-white text-lg md:text-xl font-medium leading-relaxed mt-3 [&_ul]:list-disc [&_ul]:pl-5 [&_ul]:my-2 [&_ol]:list-decimal [&_ol]:pl-5 [&_ol]:my-2 [&_li]:mb-1 [&_p]:mb-3 last:[&_p]:mb-0">
          {hasGaps ? (
            <p lang="en" className="whitespace-pre-line">
              {renderGapStem(
                question.question,
                Object.fromEntries(gapNumbers.map((number) => [number, chosenText])),
              )}
            </p>
          ) : (
            <ReactMarkdown components={MARKDOWN_COMPONENTS}>{question.question}</ReactMarkdown>
          )}
        </div>
      </div>

      {question.options && Object.keys(question.options).length > 0 ? (
        <div className="flex flex-col gap-2">
          {shuffledOptions.map(([key, text], idx) => (
            <button
              key={key}
              type="button"
              aria-pressed={chosen === key}
              onClick={() => select(key)}
              className={`w-full px-6 py-3.5 rounded-2xl border text-left transition-all active:scale-95 flex items-center gap-4 ${
                chosen === key
                  ? "bg-indigo-700 border-indigo-300 text-white"
                  : "bg-white/10 border-white/40 hover:bg-indigo-500/30 hover:border-indigo-400/60 text-white"
              }`}
            >
              <span className="w-7 h-7 rounded-full bg-indigo-500/50 border border-indigo-400/70 flex items-center justify-center text-white font-black text-sm shrink-0">
                {idx + 1}
              </span>
              <span className="text-white font-medium" lang="en">
                {String(text)}
              </span>
            </button>
          ))}
        </div>
      ) : (
        <ChatInput
          value={inputText}
          onChange={onInputChange}
          onSend={onSend}
          placeholder={t("typeYourAnswer")}
        />
      )}
    </div>
  );
};
