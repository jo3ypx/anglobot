/**
 * src/i18n/language.ts
 *
 * Língua activa da interface (funções de módulo e um CustomEvent que
 * `useTranslation` escuta para voltar a renderizar).
 *
 * A língua escolhida é "en", "pt-PT", "pt-BR" ou "es", com prioridade
 * onboarding > perfil > inglês. Quando é inglês, a variante (en-GB ou
 * en-US) segue a variante que o utilizador está a aprender
 * (`setLearningVariant`), com en-GB por omissão.
 *
 * Durante uma avaliação com o guard activo (`setAssessmentEnglishLock`),
 * a interface fica em inglês da variante de aprendizagem, seja qual for a
 * língua escolhida.
 */

/** As cinco línguas em que cada chave de tradução tem de ter entrada. */
export type SupportedLanguage = "en-GB" | "en-US" | "pt-PT" | "pt-BR" | "es";

/** Língua escolhida pelo utilizador, antes de resolver a variante do inglês. */
export type RawLanguageChoice = "en" | "pt-PT" | "pt-BR" | "es";

/** Evento disparado sempre que o resultado de `getActiveLanguage` pode mudar. */
export const LANG_CHANGE_EVENT = "anglobot:lang-change";

/** Língua escolhida no onboarding, que ganha à do perfil; null antes da escolha. */
let _onboardingLang: RawLanguageChoice | null = null;
/** Língua da conta ou a escolhida nas páginas de autenticação; null quando não há. */
let _profileLang: RawLanguageChoice | null = null;
/** Variante de inglês que o aluno aprende, que decide entre en-GB e en-US. */
let _learningVariant: "UK" | "US" | null = null;
/** true põe a interface em inglês durante uma avaliação, seja qual for a língua escolhida. */
let _assessmentEnglishLock = false;

/** Grava a língua do onboarding e dispara `LANG_CHANGE_EVENT`. */
export function setOnboardingLanguage(lang: RawLanguageChoice | null) {
  _onboardingLang = lang;
  window.dispatchEvent(new CustomEvent(LANG_CHANGE_EVENT));
}

/** Grava a língua do perfil e dispara `LANG_CHANGE_EVENT`. */
export function setProfileLanguage(lang: RawLanguageChoice | null) {
  _profileLang = lang;
  window.dispatchEvent(new CustomEvent(LANG_CHANGE_EVENT));
}

/** A língua da interface da conta (ou a escolhida nas páginas de autenticação), ou null. */
export function getProfileLanguage(): RawLanguageChoice | null {
  return _profileLang;
}

/**
 * Regista a variante de inglês que o utilizador está a aprender (UK/US).
 * Decide entre en-GB e en-US quando a interface está em inglês.
 */
export function setLearningVariant(variant: "UK" | "US" | null) {
  _learningVariant = variant;
  window.dispatchEvent(new CustomEvent(LANG_CHANGE_EVENT));
}

/**
 * Liga ou desliga a interface em inglês durante uma avaliação com o guard
 * activo. Ligado, `getActiveLanguage` ignora a língua escolhida.
 */
export function setAssessmentEnglishLock(locked: boolean) {
  if (_assessmentEnglishLock === locked) return;
  _assessmentEnglishLock = locked;
  window.dispatchEvent(new CustomEvent(LANG_CHANGE_EVENT));
}

/**
 * Língua activa: inglês da variante de aprendizagem durante uma avaliação;
 * senão, onboarding > perfil > inglês, com a variante do inglês resolvida
 * pela variante de aprendizagem (en-GB por omissão).
 */
export function getActiveLanguage(): SupportedLanguage {
  const raw = _assessmentEnglishLock ? "en" : (_onboardingLang ?? _profileLang ?? "en");
  if (raw === "en") {
    return _learningVariant === "US" ? "en-US" : "en-GB";
  }
  return raw;
}

/**
 * O `<html lang>` segue a língua activa: o leitor de ecrã lê cada
 * língua com a voz e a pronúncia certas. É posto ao carregar este módulo e a
 * cada mudança (as definições, o seletor das páginas de autenticação, o
 * onboarding, a troca de variante, o inglês durante uma avaliação) — todas
 * passam pelos setters acima, que disparam LANG_CHANGE_EVENT.
 */
export function applyDocumentLanguage(): void {
  if (typeof document !== "undefined") document.documentElement.lang = getActiveLanguage();
}

if (typeof window !== "undefined") {
  window.addEventListener(LANG_CHANGE_EVENT, applyDocumentLanguage);
  applyDocumentLanguage();
}
