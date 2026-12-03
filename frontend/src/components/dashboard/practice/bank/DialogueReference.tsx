/**
 * src/components/dashboard/practice/bank/DialogueReference.tsx
 *
 * Material de referência de um matching (content.dialogues): os diálogos do
 * livro de onde vêm as opções ("Which of the underlined parts could each
 * phrase replace?"), cada um no seu cartão, falante a falante. As partes
 * sublinhadas (__…__) são, pela ordem, as opções A, B, C… (o loader confirma):
 * cada uma fica sublinhada, com a letra num marcador logo a seguir, e o leitor
 * de ecrã ouve "underlined part A".
 */
import React from "react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import type { DialogueLine } from "../../../../lib/practiceBank";
import { renderBold } from "../../../chat/assessment/utils/markdown";

/** Marca as partes sublinhadas de uma fala, escritas entre dois underscores de cada lado. */
const UNDERLINE = /(__[^_]+?__)/g;

/** Um pedaço de uma fala; com `letter` é uma parte sublinhada e numerada. */
type Segment = { text: string; letter?: string };

/** Cada fala partida em texto e partes sublinhadas, com a letra de cada parte pela ordem. */
function segmentDialogues(dialogues: DialogueLine[][], letters: string[]): Array<Array<{ speaker: string | null; segments: Segment[] }>> {
  let next = 0;
  const result: Array<Array<{ speaker: string | null; segments: Segment[] }>> = [];
  for (const dialogue of dialogues) {
    const lines: Array<{ speaker: string | null; segments: Segment[] }> = [];
    for (const line of dialogue) {
      const segments: Segment[] = [];
      for (const part of line.text.split(UNDERLINE)) {
        if (part.startsWith("__") && part.endsWith("__") && part.length > 4) {
          segments.push({ text: part.slice(2, -2), letter: letters[next] ?? "" });
          next += 1;
        } else if (part) {
          segments.push({ text: part });
        }
      }
      lines.push({ speaker: line.speaker, segments });
    }
    result.push(lines);
  }
  return result;
}

/**
 * Desenha as conversas de referência com as partes sublinhadas marcadas pela
 * sua letra, para as perguntas lhes poderem chamar.
 *
 * @param dialogues As conversas, cada uma uma lista de falas.
 * @param letters As letras a atribuir às partes sublinhadas, por ordem.
 */
export const DialogueReference: React.FC<{ dialogues: DialogueLine[][]; letters: string[] }> = ({ dialogues, letters }) => {
  const { t, lang } = useTranslation();
  /** As conversas já partidas em pedaços, com as letras atribuídas. */
  const segmented = segmentDialogues(dialogues, letters);

  return (
    <div className="space-y-4">
      {segmented.map((dialogue, dialogueIndex) => (
        <section key={dialogueIndex} className="rounded-2xl border border-white/10 bg-black/20 p-4">
          <h3 className="mb-2 text-xs font-black uppercase tracking-widest text-indigo-200">
            {t("practiceConversation").replace("{number}", String(dialogueIndex + 1))}
          </h3>
          <dl lang="en" className="space-y-1.5">
            {dialogue.map((line, lineIndex) => (
              <div key={lineIndex} className="grid grid-cols-[2.5rem_minmax(0,1fr)] gap-x-2">
                <dt className="font-black text-indigo-200">{line.speaker}</dt>
                <dd className="m-0 text-lg leading-relaxed text-white/90">
                  {line.segments.map((segment, index) =>
                    segment.letter === undefined ? (
                      <React.Fragment key={index}>{renderBold(segment.text)}</React.Fragment>
                    ) : (
                      <React.Fragment key={index}>
                        <u className="decoration-2 underline-offset-4">{segment.text}</u>
                        <span className="ml-1 inline-flex min-w-6 items-center justify-center rounded-md border border-amber-300/60 bg-amber-500/20 px-1 align-text-top text-xs font-black text-amber-100">
                          <span lang={lang} className="sr-only">({t("practiceUnderlinedPart").replace("{letter}", "")}</span>
                          {segment.letter}
                          <span className="sr-only">)</span>
                        </span>
                      </React.Fragment>
                    ),
                  )}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
    </div>
  );
};
