/**
 * src/components/dashboard/practice/bank/renderGapStem.tsx
 *
 * Frase com lacunas [[N]] do banco do Practice, com o texto escolhido em cada
 * lacuna (ou um espaço em branco). Uma resposta que começa por apóstrofo cola à
 * palavra anterior. O texto entre lacunas passa por renderBold (itálico e
 * negrito do livro; o loader garante que nenhum atravessa uma lacuna).
 */
import React from "react";
import { attachesToPreviousWord, splitGaps } from "../../../../lib/practiceBank";
import { renderBold } from "../../../chat/assessment/utils/markdown";

/**
 * Devolve os pedaços da frase pela ordem: o texto entre lacunas com o negrito
 * interpretado, e cada lacuna como o texto escolhido realçado ou, sem
 * escolha, um traço vazio escondido da leitura.
 *
 * @param stem Frase com os marcadores [[N]].
 * @param fills Texto escolhido para cada lacuna, pelo número da lacuna.
 */
export function renderGapStem(stem: string, fills: Record<number, string | undefined>): React.ReactNode {
  const parts = splitGaps(stem);
  return parts.map((part, index) => {
    if (typeof part === "string") {
      const next = parts[index + 1];
      const nextFill = typeof next === "number" ? fills[next] : undefined;
      const text = nextFill && attachesToPreviousWord(nextFill) ? part.replace(/\s+$/, "") : part;
      return <React.Fragment key={index}>{renderBold(text)}</React.Fragment>;
    }
    const fill = fills[part];
    return fill ? (
      <span key={index} className="rounded bg-indigo-500/20 px-1 font-bold text-indigo-100">
        {fill}
      </span>
    ) : (
      <span key={index} className="inline-block min-w-16 border-b-2 border-white/60 align-baseline" aria-hidden="true">
        {"\u00a0"}
      </span>
    );
  });
}

