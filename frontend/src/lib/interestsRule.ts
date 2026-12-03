/**
 * src/lib/interestsRule.ts
 *
 * A regra dos interesses, igual no onboarding, no perfil e no servidor
 * (serializers/account/auth.py:validate_interests): pelo menos 2.
 */

/** Número mínimo de interesses que o aluno tem de escolher. */
export const INTERESTS_MIN = 2;

/** Quantos interesses faltam escolher (0 quando já chega). */
export function interestsMissing(selected: number): number {
  return Math.max(0, INTERESTS_MIN - selected);
}

/** O texto da linha "Escolhe pelo menos 2", ou "" quando já chega. */
export function interestsMissingText(selected: number, t: (key: string) => string): string {
  const missing = interestsMissing(selected);
  if (missing === 0) return "";
  return t(missing === 1 ? "interestsMissingOne" : "interestsMissingMany").replace("{n}", String(missing));
}
