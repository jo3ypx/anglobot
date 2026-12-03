/**
 * src/components/dashboard/practice/word/WordEntry.tsx
 *
 * Uma palavra da Word of the Day, desenhada da mesma maneira na página e no
 * modal *Ver* das *Palavras guardadas*:
 *
 *   - a palavra (título);
 *   - **uma só linha de marcas**, todas com o mesmo `Chip` (mesma altura,
 *     padding, raio e tamanho de letra; só muda a cor): nível, tipo, fonética,
 *     variante, plural, *phrasal verb*, *idiom*;
 *   - as definições, cada uma numa grelha de duas colunas — o número numa
 *     coluna fixa e, na segunda, a definição com o exemplo por baixo — para o
 *     exemplo ficar alinhado com o texto da definição sem margens à mão.
 */
import React from "react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";

/** As marcas de uma palavra (as da página da Word of the Day), cada uma opcional. */
export interface WordDetails {
  /** Transcrição fonética, numa marca com letra monoespaçada. */
  phonetic?: string;
  /** Classe da palavra (por exemplo "noun"), numa marca cinzenta. */
  type?: string;
  /** Forma do plural, numa marca com o rótulo traduzido à frente. */
  plural?: string;
  /** true acrescenta a marca de phrasal verb. */
  is_phrasal_verb?: boolean;
  /** true acrescenta a marca de idiom. */
  is_idiom?: boolean;
}

/** O que o WordEntry mostra de uma palavra. */
export interface WordEntryData extends WordDetails {
  /** A palavra, no título da entrada. */
  word: string;
  /** Nível CEFR da palavra, na primeira marca da linha. */
  level?: string;
  /** Variante do inglês; "US" pinta a marca de vermelho, tudo o resto de azul. */
  variant?: string;
  /** Definições, numeradas pela ordem em que vêm. */
  definitions?: string[];
  /** Exemplos de uso, emparelhados com as definições pelo índice. */
  examples?: string[];
}

/** O que a marca diz, que é o que lhe decide a cor. */
type ChipTone = "level" | "type" | "phonetic" | "uk" | "us" | "plural" | "phrasal" | "idiom";

/** Classes de cada tipo de marca. */
const CHIP_TONES: Record<ChipTone, string> = {
  level: "border-blue-400/40 bg-blue-500/15 text-blue-100",
  type: "border-white/25 bg-white/5 text-white/90",
  phonetic: "border-white/25 bg-white/5 text-white/90 font-mono",
  uk: "border-blue-400/40 bg-blue-500/10 text-blue-200",
  us: "border-red-400/40 bg-red-500/10 text-red-200",
  plural: "border-white/25 bg-white/5 text-white/90",
  phrasal: "border-violet-400/40 bg-violet-500/10 text-violet-200",
  idiom: "border-amber-400/40 bg-amber-500/10 text-amber-200",
};

/**
 * Marcas cujo texto não pode ir a versais: a transcrição fonética, onde o
 * text-transform troca cada símbolo do AFI pela sua maiúscula Unicode (ə→Ə,
 * ɪ→Ɩ, ʃ→Ʃ) e torna a transcrição ilegível, e a forma do plural, que é uma
 * palavra inglesa e não um rótulo.
 *
 * A caixa decide-se aqui, e não por uma classe de anulação na tabela das
 * cores: duas utilidades da mesma propriedade têm a mesma especificidade, e
 * quem ganha é a que vier mais tarde no CSS construído — que é a da forma
 * comum. Posta na tabela, a anulação não tem efeito nenhum.
 */
const LOWERCASE_TONES: ReadonlySet<ChipTone> = new Set(["phonetic", "plural"]);

/** Uma marca: a mesma forma para todas, só muda a cor e a caixa do texto. */
export const Chip: React.FC<{ tone: ChipTone; children: React.ReactNode; lang?: string }> = ({ tone, children, lang }) => (
  <span
    lang={lang}
    data-chip={tone}
    className={`inline-flex h-7 items-center rounded-lg border px-2.5 text-xs font-bold ${
      LOWERCASE_TONES.has(tone) ? "normal-case tracking-normal" : "uppercase tracking-wider"
    } ${CHIP_TONES[tone]}`}
  >
    {children}
  </span>
);

/** As marcas de uma palavra, pela ordem da linha (as que existem). */
export const WordChips: React.FC<{ entry: WordEntryData }> = ({ entry }) => {
  const { t } = useTranslation();
  return (
    <div className="flex flex-wrap items-center gap-2" data-testid="word-chips">
      {entry.level && <Chip tone="level">{entry.level}</Chip>}
      {entry.type && <Chip tone="type" lang="en">{entry.type}</Chip>}
      {entry.phonetic && <Chip tone="phonetic">{entry.phonetic}</Chip>}
      {entry.variant && <Chip tone={entry.variant === "US" ? "us" : "uk"}>{entry.variant}</Chip>}
      {entry.plural && (
        <Chip tone="plural">
          {t("pluralLabel")}&nbsp;<b lang="en">{entry.plural}</b>
        </Chip>
      )}
      {entry.is_phrasal_verb && <Chip tone="phrasal">{t("phrasalVerbTag")}</Chip>}
      {entry.is_idiom && <Chip tone="idiom">{t("idiomTag")}</Chip>}
    </div>
  );
};

/**
 * Desenha a entrada de uma palavra: a palavra, as marcas que ela tiver, as
 * definições numeradas e os exemplos.
 *
 * @param entry Os dados da palavra.
 * @param titleId Id do `<h2>`, para outro elemento lhe poder apontar.
 */
export const WordEntry: React.FC<{ entry: WordEntryData; titleId?: string }> = ({ entry, titleId }) => {
  /** Definições da palavra; vazio quando não vieram. */
  const definitions = entry.definitions ?? [];
  /** Exemplos de uso; vazio quando não vieram. */
  const examples = entry.examples ?? [];
  return (
    <article className="w-full text-left">
      <h2
        id={titleId}
        lang="en"
        className="break-words text-4xl font-black tracking-tight text-white md:text-6xl"
      >
        {entry.word}
      </h2>
      <div className="mt-4">
        <WordChips entry={entry} />
      </div>
      {definitions.length > 0 && (
        <ol className="mt-6 space-y-4" data-testid="word-definitions">
          {definitions.map((definition, index) => (
            <li key={index} className="grid grid-cols-[2rem_1fr] gap-x-3">
              <span aria-hidden="true" className="pt-0.5 text-lg font-black text-blue-300">
                {index + 1}
              </span>
              <div className="min-w-0 space-y-2" data-testid="word-definition">
                <p lang="en" className="text-lg leading-relaxed text-white/90">
                  {definition}
                </p>
                {examples[index] && (
                  <p lang="en" className="border-l-2 border-blue-400/40 pl-3 text-base italic text-blue-200">
                    {examples[index]}
                  </p>
                )}
              </div>
            </li>
          ))}
        </ol>
      )}
    </article>
  );
};
