/**
 * src/lib/savedFilters.ts
 *
 * Os filtros do cartão *Guardados* (pages/dashboard/practice/Saved.tsx) e a
 * contagem de cada um.
 */
import type { SavedSectionItem } from "../hooks/dashboard/practice/useSavedSections";

/** Os filtros, pela ordem do topo: as palavras e as fichas de cada skill. */
export const SAVED_FILTERS = ["words", "vocabulary", "grammar", "speaking", "writing"] as const;

/** Um dos valores de SAVED_FILTERS. */
export type SavedFilter = (typeof SAVED_FILTERS)[number];

/**
 * Caminho do cartão *Guardados* com um filtro já escolhido. É assim que as
 * outras páginas do Practice lá entram: quem vem da gramática quer as secções
 * de gramática, não a primeira lista que tenha alguma coisa.
 */
export const savedPath = (filter: SavedFilter): string =>
  `/dashboard/practice/saved?filter=${filter}`;

/** A chave do nome de cada filtro: as fichas com o nome da tab do step (Vocabulary, Grammar…). */
export const FILTER_KEYS: Record<SavedFilter, string> = {
  words: "savedFilterWords",
  vocabulary: "vocabulary",
  grammar: "grammar",
  speaking: "speaking",
  writing: "writing",
};

/**
 * Quantos itens tem cada filtro. As palavras chegam já contadas; as fichas são
 * contadas pelo seu `skill`, e as que trouxerem um skill fora dos quatro (ou o
 * próprio "words") são ignoradas em vez de criarem um filtro novo.
 */
export function savedCounts(words: number, sections: Pick<SavedSectionItem, "skill">[]): Record<SavedFilter, number> {
  const counts: Record<SavedFilter, number> = { words, vocabulary: 0, grammar: 0, speaking: 0, writing: 0 };
  for (const item of sections) {
    if (item.skill in counts && item.skill !== "words") counts[item.skill as SavedFilter] += 1;
  }
  return counts;
}
