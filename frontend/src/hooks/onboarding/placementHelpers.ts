/**
 * src/hooks/onboarding/placementHelpers.ts
 *
 * Funções puras usadas por usePlacementFlow.ts: normalização da resposta
 * do utilizador e ordem aleatória das opções.
 */

/**
 * Normaliza uma resposta do teste de nivelamento: retira espaços nas
 * pontas e passa a maiúscula uma resposta de uma só letra entre A e D.
 *
 * @param value Resposta tal como foi dada.
 * @returns A letra em maiúscula, ou o texto sem espaços nas pontas.
 */
export const normalisePlacementAnswer = (value: string): string => {
  const trimmed = value.trim();
  if (/^[A-Da-d]$/.test(trimmed)) return trimmed.toUpperCase();
  return trimmed;
};

/**
 * Devolve uma cópia da lista em ordem aleatória (Fisher–Yates). A lista
 * original não é alterada.
 *
 * @param entries Lista a baralhar.
 */
export const shuffleEntries = <T>(entries: T[]): T[] => {
  const copy = [...entries];
  for (let i = copy.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
};
