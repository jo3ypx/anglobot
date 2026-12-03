/**
 * src/lib/cefrLabels.ts
 *
 * Nome descritivo de cada nível CEFR, igual em toda a app
 * 
 */

import type { CEFRLevel } from "../types";

/** Chave de tradução do nome de cada nível (i18n/common/cefr_levels.ts). */
const CEFR_LABEL_KEYS: Record<CEFRLevel, string> = {
  A1: "cefrStarter",
  A2: "cefrElementary",
  B1: "cefrPreIntermediate",
  B2: "cefrUpperIntermediate",
  C1: "cefrAdvanced",
  C2: "cefrProficiency",
};

/**
 * A chave de tradução do nível, ou o próprio código quando não for um dos
 * seis: assim um código inesperado aparece tal e qual em vez de desaparecer.
 */
export function cefrLabelKey(code: string): string {
  return CEFR_LABEL_KEYS[code as CEFRLevel] ?? code;
}
