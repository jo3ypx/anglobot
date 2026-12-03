/**
 * src/lib/savedWord.ts
 *
 * Uma palavra guardada da Word of the Day e o tema do free talk sobre ela
 * (usados pela Word of the Day e pelo cartão *Guardados*).
 */
import type { WordDetails } from "../components/dashboard/practice/word/WordEntry";

/** Uma palavra guardada (GET /api/vocabulary/bank/, resposta do POST /api/vocabulary/add/). */
export interface SavedWord {
  /** Identificador da entrada no banco, usado para a apagar. */
  id: number;
  /** A palavra em inglês. */
  word: string;
  /** O nível CEFR a que a palavra foi atribuída. */
  level: string;
  /** A variante ("UK"/"US") em que foi guardada. */
  variant: string;
  /** As definições, pela ordem em que são mostradas. */
  definitions: string[];
  /** As frases de exemplo, pela ordem em que são mostradas. */
  examples: string[];
  /** O resto da entrada (classe gramatical, fonética, sinónimos…). */
  details: WordDetails;
  /** Data em que foi guardada; ausente na resposta do POST. */
  created_at?: string;
}

/** O tema do free talk sobre uma palavra: a palavra, a 1.ª definição e o 1.º exemplo. */
export function buildWordDiscussionTopic(w: { word: string; definitions?: string[]; examples?: string[] }): string {
  const parts = [`the word "${w.word}"`];
  if (w.definitions?.[0]) parts.push(`(meaning: ${w.definitions[0]})`);
  if (w.examples?.[0]) parts.push(`e.g. "${w.examples[0]}"`);
  return parts.join(" ");
}
