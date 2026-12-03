/**
 * src/lib/interestLabels.ts
 *
 * Chave de tradução do nome de cada interesse, pelo slug do catálogo
 * (backend/api/fixtures/onboarding/interests.json). Um slug sem chave usa o
 * `label` em inglês que vem do backend.
 */

/** Slug do catálogo para a chave de i18n do nome do interesse. */
const INTEREST_LABEL_KEYS: Record<string, string> = {
  books: "interestBooks",
  entertainment: "interestEntertainment",
  animals: "interestAnimals",
  travels: "interestTravels",
  food: "interestFood",
  music: "interestMusic",
  gaming: "interestGaming",
  tech: "interestTech",
};

/** Nome do interesse na língua da interface. */
export function interestLabel(
  slug: string,
  backendLabel: string | undefined,
  t: (key: string) => string,
): string {
  const key = INTEREST_LABEL_KEYS[slug];
  return key ? t(key) : (backendLabel ?? slug);
}
