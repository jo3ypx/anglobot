/**
 * src/lib/onboardingSteps.ts
 *
 * A ordem dos cinco passos da configuração inicial, e a única lista dela.
 *
 * Estava escrita em três sítios: as rotas do `App.tsx`, a tabela
 * `PATH_TO_INDEX` da barra de progresso, e o tipo do `resetStep` do
 * `OnboardingContext.tsx`. Três cópias de uma ordem que tem de ser a mesma, e
 * nada que as prendesse uma à outra.
 *
 * Daqui saem a barra ("passo N de cinco" e a largura), o tipo dos passos que
 * têm estado para limpar, e o destino do redireccionamento inicial do
 * `/onboarding`. **As cinco `<Route path>` do `App.tsx` continuam escritas à
 * mão** — são JSX, uma por página carregada com `React.lazy`, e gerá-las desta
 * lista era reescrever o encaminhamento para poupar cinco literais. É o teste
 * desta lista que as prende (`src/tests/onboardingSteps.test.ts`).
 *
 * O servidor não tem esta ordem em sítio nenhum: o onboarding só lhe fala no
 * fim, e os passos são todos do browser.
 */

/** Os cinco passos, pelo último segmento da sua rota e pela ordem em que correm. */
export const ONBOARDING_STEPS = [
  "native-language",
  "avatar-name",
  "english-variant",
  "voice-selection",
  "interests",
] as const;

/** Último segmento da rota de um passo da configuração inicial. */
export type OnboardingStep = (typeof ONBOARDING_STEPS)[number];

/**
 * Os passos que recolhem dados e por isso têm o que limpar ao voltar atrás.
 * O último (`interests`) não entra: o que ele recolhe é limpo pela própria
 * página, e não há passo para onde voltar a partir dele.
 */
export type ResettableOnboardingStep = Exclude<OnboardingStep, "interests">;

/** Posição de cada passo na ordem; uma rota desconhecida não está aqui. */
export const ONBOARDING_STEP_INDEX: Record<string, number> = Object.fromEntries(
  ONBOARDING_STEPS.map((step, index) => [step, index]),
);

/** O primeiro passo, que é onde `/onboarding` entra. */
export const FIRST_ONBOARDING_STEP: OnboardingStep = ONBOARDING_STEPS[0];
