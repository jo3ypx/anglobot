/**
 * src/components/dashboard/practice/bank/LetterCard.tsx
 *
 * Carta em papel do banco do Practice (SOURCE_TYPE: letter): saudação,
 * parágrafos e fecho, sem a janela de email. No reading, os parágrafos que o
 * livro numera (as perguntas referem-se a eles) mostram o número à esquerda,
 * como no livro; no writing, a mesma carta é o modelo e não leva números.
 * Um artigo do reading com parágrafos numerados usa o mesmo cartão, com o
 * título por cima.
 *
 * As linhas de um parágrafo ficam como no ficheiro (o fecho "Best wishes," e
 * o nome ficam em duas linhas). O número de cada parágrafo é lido pelo leitor
 * de ecrã como "Parágrafo N" na língua da interface.
 */
import React from "react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import { renderBold } from "../../../chat/assessment/utils/markdown";

/** Um parágrafo do texto, com o seu número quando o exercício os numera. */
export interface LetterParagraph {
  /** Número do parágrafo; null num texto sem numeração. */
  number: number | null;
  /** Texto do parágrafo. */
  text: string;
}

/** Props do `LetterCard`. */
interface LetterCardProps {
  /** Parágrafos do texto, pela ordem em que aparecem. */
  paragraphs: LetterParagraph[];
  /** Título do artigo (só num artigo com parágrafos numerados). */
  title?: string | null;
}

/**
 * Desenha o texto num cartão. Se algum parágrafo tiver número, todos são
 * desenhados em duas colunas, com o número à esquerda.
 */
export const LetterCard: React.FC<LetterCardProps> = ({ paragraphs, title }) => {
  const { t } = useTranslation();
  /** O texto tem parágrafos numerados. */
  const numbered = paragraphs.some((paragraph) => paragraph.number !== null);
  return (
    <article className="space-y-4 rounded-2xl border border-white/10 bg-black/20 p-5">
      {title && (
        <h3 lang="en" className="text-center text-xl font-black text-white">
          {renderBold(title)}
        </h3>
      )}
      {paragraphs.map((paragraph, index) =>
        numbered ? (
          <div key={index} className="grid grid-cols-[1.75rem_minmax(0,1fr)] gap-x-2">
            <span aria-hidden="true" className="text-lg font-bold leading-relaxed text-indigo-200">
              {paragraph.number ?? ""}
            </span>
            <p className="whitespace-pre-line text-lg leading-relaxed text-white/90">
              {paragraph.number !== null && (
                <span className="sr-only">
                  {t("practiceLetterParagraph").replace("{number}", String(paragraph.number))}:{" "}
                </span>
              )}
              <span lang="en">{renderBold(paragraph.text)}</span>
            </p>
          </div>
        ) : (
          <p key={index} lang="en" className="whitespace-pre-line text-lg leading-relaxed text-white/90">
            {renderBold(paragraph.text)}
          </p>
        ),
      )}
    </article>
  );
};
