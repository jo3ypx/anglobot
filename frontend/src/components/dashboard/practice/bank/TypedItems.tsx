/**
 * src/components/dashboard/practice/bank/TypedItems.tsx
 *
 * Exercícios de resposta construída do banco do Practice, todos por toque (sem
 * arrastar):
 * - GapWordBox: tocar numa lacuna e depois numa palavra da caixa; a palavra usada
 *   fica riscada e só pode estar num sítio; tocar numa lacuna preenchida
 *   esvazia-a. Um item com duas lacunas (a segunda com part_of) mostra-se
 *   num só cartão. A caixa fica presa ao topo enquanto há frases (D1), excepto
 *   numa parte de caixa de um listening, onde o leitor de áudio já está preso.
 *   O balão de fala do livro (bubble) fica por cima da frase, e as letras que o
 *   livro imprime à volta da lacuna (hint) ficam dentro da lacuna vazia. Um
 *   texto ou diálogo do livro (lines) fica num só cartão, com as lacunas no
 *   sítio e o exemplo resolvido; a palavra que começa uma frase aparece com
 *   maiúscula (gapDisplayForm), como na chave;
 * - GapVerbBox: a mesma caixa, com verbos; o verbo escolhido fica ao lado da
 *   frase e o aluno escreve a forma em cada lacuna dessa frase;
 * - WordOrder: tocar nos blocos pela ordem; tocar num bloco colocado devolve-o;
 * - LetterOrder: o mesmo com as letras trocadas de uma palavra; a palavra
 *   aparece na lacuna da frase e só conta como resposta com todas as letras
 *   usadas;
 * - WordInsertion: marcas entre as palavras; tocar numa põe lá a palavra;
 * - SentenceCorrection: a frase a corrigir fica por cima e já vem escrita na
 *   caixa de resposta, onde o aluno a corrige; um botão repõe a frase dada;
 * - GapVerbForm: texto ou diálogo com uma caixa de texto em cada lacuna. Os
 *   mini-diálogos separados do livro (conversation) ficam cada um no seu
 *   cartão, numerado pelas suas lacunas, e o do exemplo com o estilo de
 *   exemplo. As letras que o livro dá no início de uma palavra (hint) ficam
 *   fixas antes da caixa, e a palavra inteira aparece quando fica certa; o
 *   texto de apoio (source) fica ao lado, como o texto de um reading.
 * A resposta de cada pergunta é sempre o texto que o backend compara.
 */
import React, { useState } from "react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import {
  gapDisplayForm,
  insertWord,
  insertionTokens,
  isEditable,
  joinLetters,
  joinWordOrder,
  resultFor,
  splitGaps,
  type BankItem,
  type DialogueLine,
} from "../../../../lib/practiceBank";
import { renderBold } from "../../../chat/assessment/utils/markdown";
import { WordBox } from "./WordBox";
import { ItemFeedback } from "./ItemFeedback";
import { SpeechBubble } from "./SpeechBubble";
import { renderGapStem } from "./renderGapStem";
import { ReferenceSplit } from "../../../chat/assessment/shared/ui/ReferenceSplit";
import type { BankItemsProps } from "./itemProps";

/** Props do `GapWordBox`: as comuns do banco mais as suas. */
interface GapWordBoxProps extends BankItemsProps {
  /** false quando outra barra já está presa ao topo (o leitor de um listening). */
  stickyBox?: boolean;
  /** Endereço das fotografias das perguntas (IMAGE:); sem ele, não se mostram. */
  mediaUrl?: (file: string) => string;
}

/**
 * Classes de uma lacuna, pela ordem de prioridade: o resultado da correcção,
 * depois o foco, depois estar preenchida ou vazia.
 */
function gapClasses(filled: boolean, active: boolean, result: ReturnType<typeof resultFor>): string {
  if (result && filled) return result.correct ? "border-emerald-300 bg-emerald-800 text-white" : "border-red-300 bg-red-800 text-white";
  if (active) return "border-indigo-200 bg-indigo-700 text-white";
  return filled ? "border-indigo-300/70 bg-indigo-500/30 text-white" : "border-white/60 bg-white/10 text-white/80";
}

/**
 * Frases com lacunas preenchidas a partir de uma caixa de palavras presa ao
 * topo: escolhe-se a lacuna e depois a palavra.
 */
export const GapWordBox: React.FC<GapWordBoxProps> = ({ content, answers, onAnswer, grade, stickyBox = true, mediaUrl }) => {
  const { t } = useTranslation();
  /** Lacuna escolhida, à espera de uma palavra; null quando nenhuma o está. */
  const [activeGap, setActiveGap] = useState<number | null>(null);
  /** Frases com lacunas do exercício. */
  const questions = content.questions;
  /** Palavras da caixa, pela ordem em que vêm. */
  const boxWords = content.box ?? [];
  const exampleWord = content.example?.answer;

  const usedBy = (word: string) =>
    questions.find((q) => (answers[String(q.number)] ?? "") === word)?.number;

  const chooseWord = (word: string) => {
    if (activeGap === null || !isEditable(activeGap, grade)) return;
    const previous = usedBy(word);
    if (previous !== undefined && previous !== activeGap) onAnswer(previous, "");
    onAnswer(activeGap, word);
    const next = questions.find((q) => q.number !== activeGap && !answers[String(q.number)] && isEditable(q.number, grade));
    setActiveGap(next ? next.number : null);
  };

  const hintFor = (number: number) => questions.find((q) => q.number === number)?.hint;

  /**
   * Uma lacuna da caixa de palavras.
   *
   * `numbered` diz se o número vai ao lado dela: vai num texto corrido, onde
   * não há frase numerada a que pertença, e numa frase com mais do que uma
   * lacuna, onde a numeração à frente da frase não chegaria para as distinguir
   * sem escrever um intervalo. Numa frase com uma só lacuna não vai: a frase já
   * leva o número à frente.
   */
  const gapButton = (number: number, before = "", numbered = false) => {
    const value = gapDisplayForm(answers[String(number)] ?? "", before);
    const editable = isEditable(number, grade);
    const hint = hintFor(number);
    const gapLabel = t("gapNumberLabel").replace("{number}", String(number));
    const label = value
      ? `${gapLabel}: ${value}`
      : hint
        ? `${gapLabel}, ${t("practiceGapLetters").replace("{letters}", hint)}`
        : gapLabel;
    const caixa = (
      <button
        type="button"
        disabled={!editable}
        aria-pressed={activeGap === number}
        aria-label={label}
        onClick={() => {
          if (value && activeGap === number) {
            onAnswer(number, "");
            return;
          }
          setActiveGap(number);
        }}
        className={`inline-flex min-h-11 min-w-20 items-center justify-center rounded-lg border-2 px-3 align-middle text-base font-bold transition-colors disabled:cursor-default ${gapClasses(Boolean(value), activeGap === number, resultFor(number, grade))}`}
      >
        {value || hint}
      </button>
    );
    if (!numbered) return <span className="mx-1 whitespace-nowrap">{caixa}</span>;
    return (
      <span className="mx-1 whitespace-nowrap">
        <span className="gap-number" aria-hidden="true">{number}</span>
        {caixa}
      </span>
    );
  };

  const renderText = (text: string, numbers: number[], numbered = false) => {
    const parts = splitGaps(text);
    return parts.map((part, index) => {
      if (typeof part === "string") return <React.Fragment key={index}>{renderBold(part)}</React.Fragment>;
      const before = typeof parts[index - 1] === "string" ? (parts[index - 1] as string) : index === 0 ? "" : " ";
      if (part === 0 && exampleWord) {
        // O exemplo do livro, resolvido no sítio (texto com TEXT:).
        return (
          <span key={index} className="mx-1 rounded bg-indigo-700 px-2 py-0.5 font-bold text-white">
            <span className="sr-only">{`${t("practiceExample")}: `}</span>
            {gapDisplayForm(exampleWord, before)}
          </span>
        );
      }
      return numbers.includes(part) ? <React.Fragment key={index}>{gapButton(part, before, numbered)}</React.Fragment> : null;
    });
  };

  const box = (
    <WordBox
      label={t("practiceWordBox")}
      words={boxWords}
      isUsed={(word) => word === exampleWord || usedBy(word) !== undefined}
      isDisabled={(word) => word === exampleWord || activeGap === null || !isEditable(activeGap, grade)}
      onSelect={chooseWord}
      sticky={stickyBox}
    />
  );

  if (content.lines && content.lines.length > 0) {
    // Texto ou diálogo do livro num só cartão, com as lacunas no sítio.
    const allNumbers = questions.map((q) => q.number);
    const dialogue = content.lines.some((line) => line.speaker);
    const narrow = content.lines.every((line) => (line.speaker ?? "").length <= 2);
    return (
      <div className="space-y-4">
        {box}
        <div className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-4" lang="en">
          {content.lines.map((line, index) =>
            dialogue ? (
              <div key={index} className={`grid gap-x-4 ${narrow ? "sm:grid-cols-[3.5rem_minmax(0,1fr)]" : "sm:grid-cols-[7rem_minmax(0,1fr)]"}`}>
                <p className="font-black text-indigo-200">{line.speaker}</p>
                <p className="text-lg leading-loose text-white">{renderText(line.text, allNumbers, true)}</p>
              </div>
            ) : (
              <p key={index} className="text-lg leading-loose text-white">{renderText(line.text, allNumbers, true)}</p>
            ),
          )}
        </div>
        {allNumbers.some((number) => resultFor(number, grade)) && (
          <div className="space-y-2">
            {allNumbers.map((number) => {
              const result = resultFor(number, grade);
              return result ? (
                <ItemFeedback key={number} result={result} answerLabel={result.given || undefined} />
              ) : null;
            })}
          </div>
        )}
      </div>
    );
  }

  // Um item do livro com duas lacunas: a segunda é uma pergunta com part_of,
  // mostrada dentro da frase ou do diálogo da primeira.
  const items = questions
    .filter((question) => question.part_of === undefined)
    .map((question) => ({
      question,
      numbers: [question.number, ...questions.filter((q) => q.part_of === question.number).map((q) => q.number)],
    }));

  return (
    <div className="space-y-4">
      {box}

      {content.example?.stem && (
        <div className="rounded-2xl border border-dashed border-indigo-300/60 bg-indigo-500/10 p-4">
          <p className="mb-1 text-xs font-black uppercase tracking-widest text-amber-200">{t("practiceExample")}</p>
          {content.example.bubble && <SpeechBubble text={content.example.bubble} />}
          <p lang="en" className="text-lg leading-relaxed text-white">{renderGapStem(content.example.stem, { 0: exampleWord })}</p>
        </div>
      )}

      {items.map(({ question, numbers }) => {
        // A frase leva sempre um número à frente, e um só: com duas lacunas, o
        // intervalo («1–2.») dizia o que as lacunas passaram a dizer por si.
        const label = `${question.number}.`;
        return (
          <React.Fragment key={question.number}>
          {question.image && mediaUrl && (
            <img
              src={mediaUrl(question.image)}
              alt={question.image_alt ?? ""}
              className="w-full max-w-2xl rounded-2xl border border-white/10"
            />
          )}
          <div className="rounded-2xl border border-white/10 bg-black/20 p-4" lang="en">
            {question.bubble && <SpeechBubble text={question.bubble} />}
            {question.dialogue ? (
              <div className="flex gap-2">
                <span className="text-lg font-black leading-loose text-indigo-200">{label}</span>
                <div className="space-y-1">
                  {question.dialogue.map((line, index) => (
                    <p key={index} className="text-lg leading-loose text-white">
                      {line.speaker && <span className="mr-2 font-black text-indigo-200">{line.speaker}</span>}
                      {renderText(line.text, numbers, numbers.length > 1)}
                    </p>
                  ))}
                </div>
              </div>
            ) : (
              <p className="text-lg leading-loose text-white">
                <span className="mr-2 font-black text-indigo-200">{label}</span>
                {renderText(question.stem ?? "", numbers, numbers.length > 1)}
              </p>
            )}
            {numbers.length > 1
              ? numbers.map((number) => {
                  const result = resultFor(number, grade);
                  return result ? (
                    <ItemFeedback key={number} result={result} answerLabel={result.given || undefined} />
                  ) : null;
                })
              : <ItemFeedback result={resultFor(question.number, grade)} />}
          </div>
          </React.Fragment>
        );
      })}
    </div>
  );
};

/** Classes da caixa de texto de uma lacuna escrita, com o estado da correcção. */
function verbInputClasses(result: ReturnType<typeof resultFor>): string {
  if (!result) return "border-white/60 bg-white/10 text-white";
  return result.correct ? "border-emerald-300 bg-emerald-800 text-white" : "border-red-300 bg-red-800 text-white";
}

/**
 * Frases com lacunas preenchidas a partir de uma caixa de verbos, que se
 * escrevem na forma que a frase pede.
 */
export const GapVerbBox: React.FC<BankItemsProps> = ({ content, answers, onAnswer, grade }) => {
  const { t } = useTranslation();
  /** Verbo da caixa que o aluno escolheu para cada item (só da interface: o backend compara a forma escrita). */
  const [chosen, setChosen] = useState<Record<number, string>>({});
  const [activeItem, setActiveItem] = useState<number | null>(null);

  const items = content.items ?? [];
  const box = content.box ?? [];
  const exampleVerb = content.example?.box_verb;
  const answerVerbs = grade?.item_verbs ?? null;

  const itemEditable = (item: BankItem) => item.gaps.some((gap) => isEditable(gap, grade));

  const chooseVerb = (verb: string) => {
    if (activeItem === null) return;
    setChosen((previous) => {
      const next: Record<number, string> = {};
      for (const [item, value] of Object.entries(previous)) {
        if (value !== verb) next[Number(item)] = value;
      }
      next[activeItem] = verb;
      return next;
    });
  };

  const renderGaps = (text: string, item: BankItem) =>
    splitGaps(text).map((part, index) => {
      const numbered = item.gaps.length > 1;
      if (typeof part === "string") return <React.Fragment key={index}>{renderBold(part)}</React.Fragment>;
      if (!item.gaps.includes(part)) return null;
      const result = resultFor(part, grade);
      return (
        <span key={index} className="mx-1 whitespace-nowrap">
          {numbered && <span className="gap-number" aria-hidden="true">{part}</span>}
          <input
            type="text"
            value={answers[String(part)] ?? ""}
            disabled={!isEditable(part, grade)}
            onFocus={() => setActiveItem(item.number)}
            onChange={(event) => onAnswer(part, event.target.value)}
            aria-label={t("answerForQuestion").replace("{number}", String(part))}
            autoCapitalize="off"
            autoCorrect="off"
            spellCheck={false}
            className={`inline-block min-h-11 w-40 rounded-lg border-2 px-2 align-middle text-base outline-none focus:border-indigo-200 disabled:cursor-default ${verbInputClasses(result)}`}
          />
        </span>
      );
    });

  return (
    <div className="space-y-4">
      <WordBox
        label={t("practiceVerbBox")}
        words={box}
        isUsed={(verb) => verb === exampleVerb || Object.values(chosen).includes(verb)}
        isDisabled={(verb) => {
          if (verb === exampleVerb || activeItem === null) return true;
          const item = items.find((entry) => entry.number === activeItem);
          return !item || !itemEditable(item);
        }}
        onSelect={chooseVerb}
      />

      {content.example?.stem && (
        <div className="rounded-2xl border border-dashed border-indigo-300/60 bg-indigo-500/10 p-4" lang="en">
          <p className="mb-1 text-xs font-black uppercase tracking-widest text-amber-200">{t("practiceExample")}</p>
          <p className="text-lg leading-relaxed text-white">
            {renderGapStem(content.example.stem, { 0: content.example.answer ?? "" })}
            {exampleVerb && <span className="ml-2 whitespace-nowrap text-sm font-bold text-indigo-200">({exampleVerb})</span>}
          </p>
        </div>
      )}

      {items.map((item) => {
        const verb = answerVerbs?.[String(item.number)] ?? chosen[item.number];
        return (
          <div
            key={item.number}
            className={`rounded-2xl border bg-black/20 p-4 ${activeItem === item.number && !grade?.final ? "border-indigo-300/70" : "border-white/10"}`}
            lang="en"
          >
            {item.dialogue ? (
              <>
                <p className="mb-2 text-xs font-black uppercase tracking-widest text-white/80">{item.number}.</p>
                <div className="space-y-2">
                  {item.dialogue.map((line, index) => (
                    <div key={index} className="grid gap-x-4 sm:grid-cols-[3.5rem_minmax(0,1fr)]">
                      <p className="font-black text-indigo-200">{line.speaker}</p>
                      <p className="text-lg leading-loose text-white">{renderGaps(line.text, item)}</p>
                    </div>
                  ))}
                </div>
              </>
            ) : (
              <p className="text-lg leading-loose text-white">
                <span className="mr-2 font-black text-indigo-200">{item.number}.</span>
                {renderGaps(item.stem ?? "", item)}
              </p>
            )}

            {verb && (
              <p className="mt-1 text-sm font-bold text-indigo-200">
                {answerVerbs ? `${t("practiceItemVerb")}: ${verb}` : `(${verb})`}
              </p>
            )}

            {item.gaps.map((gap) => {
              const result = resultFor(gap, grade);
              return result ? (
                <div key={gap}>
                  <p className="mt-1 text-xs font-black text-indigo-200">{gap}</p>
                  <ItemFeedback result={result} />
                </div>
              ) : null;
            })}
          </div>
        );
      })}
    </div>
  );
};

/**
 * Palavras baralhadas que se ordenam em frase, carregando nelas pela ordem
 * certa.
 */
export const WordOrder: React.FC<BankItemsProps> = ({ content, onAnswer, grade }) => {
  const { t } = useTranslation();
  const [orders, setOrders] = useState<Record<number, number[]>>({});

  const update = (number: number, words: string[], punctuation: string, next: number[]) => {
    setOrders((prev) => ({ ...prev, [number]: next }));
    onAnswer(number, joinWordOrder(next.map((i) => words[i]), punctuation));
  };

  return (
    <div className="space-y-4">
      {content.example?.words && content.example.answer && (
        <div className="rounded-2xl border border-dashed border-indigo-300/60 bg-indigo-500/10 p-4" lang="en">
          <p className="mb-1 text-xs font-black uppercase tracking-widest text-amber-200">{t("practiceExample")}</p>
          <p className="text-white/80">{content.example.words.join(" / ")}</p>
          <p className="text-lg font-bold text-white">{content.example.answer}</p>
        </div>
      )}
      {content.questions.map((question) => {
        const words = question.words ?? [];
        const punctuation = question.punctuation ?? "";
        const order = orders[question.number] ?? [];
        const editable = isEditable(question.number, grade);
        return (
          <div key={question.number} className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-4" lang="en">
            <p className="font-black text-indigo-200">{question.number}.</p>
            <div className="flex min-h-14 flex-wrap items-center gap-2 rounded-xl border border-white/40 bg-white/5 p-2" aria-label={t("practiceYourSentence")}>
              {order.map((wordIndex, position) => (
                <button
                  key={`${wordIndex}-${position}`}
                  type="button"
                  disabled={!editable}
                  aria-label={t("practiceRemoveWord").replace("{word}", words[wordIndex])}
                  onClick={() => update(question.number, words, punctuation, order.filter((_, p) => p !== position))}
                  className="min-h-11 rounded-lg border border-indigo-300/70 bg-indigo-500/30 px-3 text-base font-medium text-white disabled:cursor-default"
                >
                  {words[wordIndex]}
                </button>
              ))}
              {order.length > 0 && <span className="text-lg text-white">{punctuation}</span>}
            </div>
            <div className="flex flex-wrap gap-2">
              {words.map((word, wordIndex) =>
                order.includes(wordIndex) ? null : (
                  <button
                    key={wordIndex}
                    type="button"
                    disabled={!editable}
                    onClick={() => update(question.number, words, punctuation, [...order, wordIndex])}
                    className="min-h-11 rounded-lg border border-white/40 bg-white/5 px-3 text-base font-medium text-white hover:bg-white/10 disabled:cursor-default"
                  >
                    {word}
                  </button>
                ),
              )}
            </div>
            <ItemFeedback result={resultFor(question.number, grade)} />
          </div>
        );
      })}
    </div>
  );
};

/**
 * Letras baralhadas que se ordenam para formar a palavra.
 */
export const LetterOrder: React.FC<BankItemsProps> = ({ content, onAnswer, grade }) => {
  const { t } = useTranslation();
  const [orders, setOrders] = useState<Record<number, number[]>>({});

  // A resposta só é dada com todas as letras usadas: uma palavra a meio não
  // conta como respondida (o "Verificar" fica à espera).
  const update = (number: number, letters: string[], next: number[], shape?: string) => {
    setOrders((prev) => ({ ...prev, [number]: next }));
    onAnswer(number, next.length === letters.length ? joinLetters(letters, next, shape) : "");
  };

  return (
    <div className="space-y-4">
      {content.example?.stem && content.example.letters && content.example.answer && (
        <div className="rounded-2xl border border-dashed border-indigo-300/60 bg-indigo-500/10 p-4" lang="en">
          <p className="mb-1 text-xs font-black uppercase tracking-widest text-amber-200">{t("practiceExample")}</p>
          <p className="text-white/80">{content.example.letters.join(" ")}</p>
          <p className="text-lg text-white">{renderGapStem(content.example.stem, { 0: content.example.answer })}</p>
        </div>
      )}
      {content.questions.map((question) => {
        const letters = question.letters ?? [];
        const order = orders[question.number] ?? [];
        const editable = isEditable(question.number, grade);
        const result = resultFor(question.number, grade);
        // Certa, a lacuna mostra a forma da chave (maiúsculas, espaços e pontos).
        const word =
          result?.correct && result.correct_answer
            ? result.correct_answer
            : joinLetters(letters, order, question.shape);
        return (
          <div key={question.number} className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-4" lang="en">
            <p className="text-lg leading-relaxed text-white">
              <span className="mr-2 font-black text-indigo-200">{question.number}.</span>
              {renderGapStem(question.stem ?? "", { [question.number]: word || undefined })}
            </p>
            <div className="flex min-h-14 flex-wrap items-center gap-1.5 rounded-xl border border-white/40 bg-white/5 p-2" aria-label={t("practiceYourWord")}>
              {order.map((letterIndex, position) => (
                <button
                  key={`${letterIndex}-${position}`}
                  type="button"
                  disabled={!editable}
                  aria-label={t("practiceRemoveLetter").replace("{letter}", letters[letterIndex])}
                  onClick={() =>
                    update(question.number, letters, order.filter((_, p) => p !== position), question.shape)
                  }
                  className="min-h-11 min-w-11 rounded-lg border border-indigo-300/70 bg-indigo-500/30 px-2 text-lg font-bold text-white disabled:cursor-default"
                >
                  {letters[letterIndex]}
                </button>
              ))}
            </div>
            <div className="flex flex-wrap items-center gap-1.5">
              {letters.map((letter, letterIndex) =>
                order.includes(letterIndex) ? null : (
                  <button
                    key={letterIndex}
                    type="button"
                    disabled={!editable}
                    aria-label={t("practiceAddLetter").replace("{letter}", letter)}
                    onClick={() => update(question.number, letters, [...order, letterIndex], question.shape)}
                    className="min-h-11 min-w-11 rounded-lg border border-white/40 bg-white/5 px-2 text-lg font-bold text-white hover:bg-white/10 disabled:cursor-default"
                  >
                    {letter}
                  </button>
                ),
              )}
              {editable && order.length > 0 && (
                <button
                  type="button"
                  onClick={() => update(question.number, letters, [], question.shape)}
                  className="ml-auto min-h-11 rounded-lg px-3 text-sm font-bold text-indigo-200 underline-offset-4 hover:underline"
                >
                  {t("practiceClearLetters")}
                </button>
              )}
            </div>
            <ItemFeedback result={result} />
          </div>
        );
      })}
    </div>
  );
};

/**
 * Frases com um erro, que se reescrevem certas no campo por baixo.
 */
export const SentenceCorrection: React.FC<BankItemsProps> = ({ content, answers, onAnswer, grade }) => {
  const { t } = useTranslation();

  return (
    <div className="space-y-4">
      {content.example?.sentence && content.example.answer && (
        <div className="rounded-2xl border border-dashed border-indigo-300/60 bg-indigo-500/10 p-4" lang="en">
          <p className="mb-1 text-xs font-black uppercase tracking-widest text-amber-200">{t("practiceExample")}</p>
          <p className="text-white/80 line-through decoration-white/50">{content.example.sentence}</p>
          <p className="text-lg font-bold text-white">{content.example.answer}</p>
        </div>
      )}
      {content.questions.map((question) => {
        const sentence = question.sentence ?? "";
        const value = answers[String(question.number)] ?? "";
        const editable = isEditable(question.number, grade);
        const result = resultFor(question.number, grade);
        return (
          <div key={question.number} className="space-y-2 rounded-2xl border border-white/10 bg-black/20 p-4" lang="en">
            <p className="text-white/80">
              <span className="mr-2 font-black text-indigo-200">{question.number}.</span>
              <span className="sr-only">{t("practiceSentenceToCorrect")}: </span>
              {sentence}
            </p>
            <textarea
              value={value}
              rows={2}
              disabled={!editable}
              onChange={(event) => onAnswer(question.number, event.target.value)}
              aria-label={t("answerForQuestion").replace("{number}", String(question.number))}
              autoCapitalize="off"
              autoCorrect="off"
              spellCheck={false}
              className={`block min-h-11 w-full resize-y rounded-lg border-2 px-3 py-2 text-lg outline-none focus:border-indigo-200 disabled:cursor-default ${
                result ? (result.correct ? "border-emerald-300 bg-emerald-800 text-white" : "border-red-300 bg-red-800 text-white") : "border-white/60 bg-white/10 text-white"
              }`}
            />
            {editable && value !== sentence && (
              <button
                type="button"
                onClick={() => onAnswer(question.number, sentence)}
                className="min-h-11 rounded-lg px-3 text-sm font-bold text-indigo-200 underline-offset-4 hover:underline"
              >
                {t("practiceResetSentence")}
              </button>
            )}
            <ItemFeedback result={result} />
          </div>
        );
      })}
    </div>
  );
};

/**
 * Frases a que falta uma palavra, que se insere carregando no sítio onde ela
 * entra.
 */
export const WordInsertion: React.FC<BankItemsProps> = ({ content, onAnswer, grade }) => {
  const { t } = useTranslation();
  const [positions, setPositions] = useState<Record<number, number>>({});

  return (
    <div className="space-y-4">
      {content.example?.answer && (
        <div className="rounded-2xl border border-dashed border-indigo-300/60 bg-indigo-500/10 p-4" lang="en">
          <p className="mb-1 text-xs font-black uppercase tracking-widest text-amber-200">{t("practiceExample")}</p>
          <p className="text-lg font-bold text-white">{content.example.answer}</p>
        </div>
      )}
      {content.questions.map((question) => {
        const sentence = question.sentence ?? "";
        const word = question.word ?? "";
        const tokens = insertionTokens(sentence);
        const position = positions[question.number];
        const editable = isEditable(question.number, grade);
        const choose = (next: number) => {
          if (!editable) return;
          if (next === position) {
            setPositions((prev) => {
              const copy = { ...prev };
              delete copy[question.number];
              return copy;
            });
            onAnswer(question.number, "");
            return;
          }
          setPositions((prev) => ({ ...prev, [question.number]: next }));
          onAnswer(question.number, insertWord(sentence, word, next));
        };
        const marker = (index: number) => (
          <button
            key={`m${index}`}
            type="button"
            disabled={!editable}
            aria-pressed={position === index}
            aria-label={index < tokens.length ? t("practiceInsertBefore").replace("{word}", tokens[index]) : t("practiceInsertAtEnd")}
            onClick={() => choose(index)}
            className={`min-h-11 min-w-8 rounded-lg border px-1 text-base font-black transition-colors disabled:cursor-default ${
              position === index ? "border-indigo-200 bg-indigo-700 text-white" : "border-dashed border-white/40 text-white/80 hover:bg-white/10"
            }`}
          >
            {position === index ? word : "\u2038"}
          </button>
        );
        return (
          <div key={question.number} className="space-y-2 rounded-2xl border border-white/10 bg-black/20 p-4" lang="en">
            <p className="text-base text-white/80">
              <span className="mr-2 font-black text-indigo-200">{question.number}.</span>({word})
            </p>
            <div className="flex flex-wrap items-center gap-1 text-lg text-white">
              {tokens.map((token, index) => (
                <React.Fragment key={index}>
                  {marker(index)}
                  <span>{token}</span>
                </React.Fragment>
              ))}
              {marker(tokens.length)}
            </div>
            <ItemFeedback result={resultFor(question.number, grade)} />
          </div>
        );
      })}
    </div>
  );
};

/**
 * Frases com lacunas onde se escreve a forma certa do verbo dado.
 */
export const GapVerbForm: React.FC<BankItemsProps> = ({ content, answers, onAnswer, grade }) => {
  const { t } = useTranslation();
  const numbers = new Set(content.questions.map((q) => q.number));
  const hintByNumber = new Map(content.questions.filter((q) => q.hint).map((q) => [q.number, q.hint as string]));
  const lines = content.lines ?? [];

  const gapsIn = (text: string) => splitGaps(text).filter((part): part is number => typeof part === "number");

  const renderLine = (line: DialogueLine, lineIndex: number, narrowSpeaker: boolean, numbered = false) => {
    const gaps = gapsIn(line.text).filter((number) => numbers.has(number));
    const text = (
      <p className="text-lg leading-loose text-white">
        {splitGaps(line.text).map((part, index) => {
          if (typeof part === "string") return <React.Fragment key={index}>{renderBold(part)}</React.Fragment>;
          if (part === 0) {
            return (
              <span key={index} className="mx-1 rounded bg-indigo-700 px-2 py-0.5 font-bold text-white">
                {content.example?.answer}
              </span>
            );
          }
          if (!numbers.has(part)) return null;
          const result = resultFor(part, grade);
          const hint = hintByNumber.get(part);
          if (hint && result?.correct) {
            // Certa: a palavra inteira, como no livro depois de completa.
            return (
              <span key={index} className="mx-1 rounded bg-emerald-800 px-2 py-0.5 font-bold text-white">
                {result.correct_answer ?? `${hint}${answers[String(part)] ?? ""}`}
              </span>
            );
          }
          if (hint) {
            return (
              <span key={index} className="mx-1 inline-flex items-baseline gap-0.5 align-middle">
                {numbered && <span className="gap-number" aria-hidden="true">{part}</span>}
                <span aria-hidden="true" className="text-lg font-bold text-white">{hint}</span>
                <input
                  type="text"
                  value={answers[String(part)] ?? ""}
                  disabled={!isEditable(part, grade)}
                  onChange={(event) => onAnswer(part, event.target.value)}
                  aria-label={`${t("answerForQuestion").replace("{number}", String(part))}, ${t("practiceGapLetters").replace("{letters}", hint)}`}
                  autoCapitalize="off"
                  autoCorrect="off"
                  spellCheck={false}
                  className={`min-h-11 w-40 rounded-lg border-2 px-2 text-base outline-none focus:border-indigo-200 disabled:cursor-default ${verbInputClasses(result)}`}
                />
              </span>
            );
          }
          return (
            <span key={index} className="mx-1 whitespace-nowrap">
              {numbered && <span className="gap-number" aria-hidden="true">{part}</span>}
              <input
                type="text"
                value={answers[String(part)] ?? ""}
                disabled={!isEditable(part, grade)}
                onChange={(event) => onAnswer(part, event.target.value)}
                aria-label={t("answerForQuestion").replace("{number}", String(part))}
                autoCapitalize="off"
                autoCorrect="off"
                spellCheck={false}
                className={`inline-block min-h-11 w-40 rounded-lg border-2 px-2 align-middle text-base outline-none focus:border-indigo-200 disabled:cursor-default ${verbInputClasses(result)}`}
              />
            </span>
          );
        })}
      </p>
    );
    // A correcção de cada lacuna identifica-se pela resposta do aluno, como no
    // resto do componente: o número da lacuna já está dentro dela, e repeti-lo
    // aqui punha-o como linha solta por cima do «certa»/«errada».
    const feedback = gaps.map((number) => {
      const result = resultFor(number, grade);
      return result ? (
        <ItemFeedback key={number} result={result} answerLabel={result.given || undefined} />
      ) : null;
    });
    if (line.speaker === null) {
      return (
        <div key={lineIndex}>
          {text}
          {feedback}
        </div>
      );
    }
    return (
      <div key={lineIndex} className={`grid gap-x-4 ${narrowSpeaker ? "sm:grid-cols-[3.5rem_minmax(0,1fr)]" : "sm:grid-cols-[7rem_minmax(0,1fr)]"}`}>
        <p className="font-black text-indigo-200">{line.speaker}</p>
        <div>
          {text}
          {feedback}
        </div>
      </div>
    );
  };

  // Falantes de uma letra (A/B) ficam numa coluna estreita, como no livro.
  const narrowSpeaker = lines.every((line) => (line.speaker ?? "").length <= 2);
  const conversations = [...new Set(lines.map((line) => line.conversation ?? 0))];

  // Texto de apoio do livro ("Read the text and complete the words"): ao
  // lado das frases a partir de 1024 px, no interruptor abaixo disso.
  const withSource = (body: React.ReactNode) => {
    const source = content.source;
    if (!source?.text) return body;
    return (
      <ReferenceSplit
        referenceLabel={t("readingTextView")}
        mainLabel={t("questionsView")}
        reference={
          <article lang="en" className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-5">
            {source.title && <h3 className="text-center text-xl font-black text-white">{renderBold(source.title)}</h3>}
            {source.text.split(/\n\s*\n/).map((paragraph, index) => (
              <p key={index} className="whitespace-pre-line text-lg leading-relaxed text-white/90">{renderBold(paragraph)}</p>
            ))}
          </article>
        }
      >
        {body}
      </ReferenceSplit>
    );
  };

  if (conversations.length <= 1) {
    return withSource(
      <div className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-4" lang="en">
        {lines.map((line, index) => renderLine(line, index, narrowSpeaker, true))}
      </div>,
    );
  }

  // Mini-diálogos (ou frases) separados no livro: um cartão por conversa,
  // numerado pelas suas lacunas; o do exemplo com o estilo de exemplo.
  return withSource(
    <div className="space-y-4">
      {conversations.map((conversation) => {
        const group = lines.filter((line) => (line.conversation ?? 0) === conversation);
        // Uma conversa só com a lacuna do exemplo é o exemplo; uma que também
        // tem perguntas (como a 1.ª conversa do A1) numera só as perguntas.
        const gaps = group.flatMap((line) => gapsIn(line.text)).filter((number) => number !== 0);
        const isExample = gaps.length === 0;
        // Um número à frente da conversa, e o número de cada lacuna ao lado
        // dela só quando a conversa tem mais do que uma.
        const label = `${gaps[0]}.`;
        return (
          <div
            key={conversation}
            className={`flex gap-3 rounded-2xl p-4 ${isExample ? "border border-dashed border-indigo-300/60 bg-indigo-500/10" : "border border-white/10 bg-black/20"}`}
          >
            {isExample ? null : (
              <span className="text-lg font-black leading-loose text-indigo-200">{label}</span>
            )}
            <div className="min-w-0 flex-1 space-y-1">
              {isExample && <p className="text-xs font-black uppercase tracking-widest text-amber-200">{t("practiceExample")}</p>}
              <div className="space-y-1" lang="en">
                {group.map((line, index) => renderLine(line, index, narrowSpeaker, gaps.length > 1))}
              </div>
            </div>
          </div>
        );
      })}
    </div>,
  );
};
