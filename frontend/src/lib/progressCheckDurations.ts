/**
 * src/lib/progressCheckDurations.ts
 *
 * Duração, em minutos, de cada módulo do Progress Check por nível CEFR.
 * Usada no temporizador de cada módulo e na duração estimada do cartão e do
 * modal "Before You Begin".
 *
 * A tabela tem de coincidir com PROGRESS_CHECK_MODULE_DURATIONS (+
 * PROGRESS_CHECK_MODULE_DURATIONS_OVERRIDES) em
 * backend/api/selectors/progress_check/progress_check.py.
 */

/** Minutos por módulo e por nível. */
const PROGRESS_CHECK_MODULE_DURATIONS: Record<string, Record<string, number>> = {
  listening: { A1: 6, A2: 6, B1: 8, B2: 16, C1: 16, C2: 12 },
  reading_use_of_english: { A1: 20, A2: 18, B1: 26, B2: 26, C1: 26, C2: 18 },
  writing: { A1: 10, A2: 10, B1: 10, B2: 14, C1: 15, C2: 30 },
  speaking: { A1: 8, A2: 8, B1: 8, B2: 8, C1: 12, C2: 9 },
};

/** Ordem dos módulos do Progress Check. */
export const PROGRESS_CHECK_MODULE_ORDER = [
  "listening",
  "reading_use_of_english",
  "writing",
  "speaking",
];

/** Minutos de um módulo num nível; 15 quando o módulo ou o nível não estão na tabela. */
export function getProgressCheckModuleDuration(module: string, level: string): number {
  return PROGRESS_CHECK_MODULE_DURATIONS[module]?.[level] ?? 15;
}

/**
 * Soma dos minutos dos quatro módulos num nível. Para mostrar, formatar com
 * `formatExamDuration` (lib/examDurations.ts).
 */
export function getTotalProgressCheckDuration(level: string): number {
  return PROGRESS_CHECK_MODULE_ORDER.reduce(
    (total, mod) => total + getProgressCheckModuleDuration(mod, level),
    0,
  );
}
