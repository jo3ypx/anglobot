/**
 * src/components/dashboard/practice/bank/SpeechBubble.tsx
 *
 * Balão de fala de um item do gap_word_box (BUBBLE: no ficheiro): o que a
 * pessoa da foto do livro diz, sem a foto. Fica por cima da frase com a
 * lacuna, com a ponta virada para ela, como no livro.
 *
 * O fundo é opaco (o mesmo das barras presas) para a ponta do balão não
 * sobrepor duas transparências; texto branco sobre ele passa o AAA.
 */
import React from "react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import { renderBold } from "../../../chat/assessment/utils/markdown";

/** O que o balão precisa para se desenhar. */
interface SpeechBubbleProps {
  /** O que a pessoa diz; o negrito do livro é interpretado. */
  text: string;
}

/**
 * Citação marcada em inglês (lang="en"), com uma legenda que só os leitores
 * de ecrã ouvem a dizer que é um balão de fala. A ponta é um quadrado rodado
 * a 45 graus, escondido da leitura.
 */
export const SpeechBubble: React.FC<SpeechBubbleProps> = ({ text }) => {
  const { t } = useTranslation();
  return (
    <figure className="relative mb-4 inline-block max-w-full rounded-2xl border-2 border-white/60 bg-[rgb(10,14,26)] px-4 py-2">
      <figcaption className="sr-only">{t("practiceSpeechBubble")}</figcaption>
      <blockquote lang="en" className="m-0 text-lg leading-relaxed text-white">
        {renderBold(text)}
      </blockquote>
      <span
        aria-hidden="true"
        className="absolute -bottom-2 left-6 h-4 w-4 rotate-45 border-b-2 border-r-2 border-white/60 bg-[rgb(10,14,26)]"
      />
    </figure>
  );
};
