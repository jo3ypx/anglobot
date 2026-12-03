/**
 * src/lib/languageMeta.ts
 *
 * Dados de cada língua da interface (`NativeLanguage`):
 *  - label: nome da língua na própria língua, mostrado nos seletores;
 *  - argos: código usado pelo motor de tradução (Argos Translate);
 *  - tts: código de voz usado pelo motor de text-to-speech;
 *  - flag: emoji da bandeira (não aparece como bandeira no Windows);
 *  - countryCode: código ISO 3166-1 alpha-2 usado por <FlagIcon />.
 *
 * "en" existe para a língua da interface; a língua materna não o inclui,
 * porque é a língua que se está a aprender e é o destino das traduções.
 * As duas listas estão em UI_LANGUAGE_IDS e NATIVE_LANGUAGE_IDS, abaixo, e
 * acompanham UserProfile.UI_LANGUAGE_CHOICES e NATIVE_LANGUAGE_CHOICES.
 */
import type { NativeLanguage } from "../context/OnboardingContext";

/**
 * Nome, bandeira e país do inglês por variante de aprendizagem. A entrada
 * "en" de LANGUAGE_META usa a variante UK, para quem não conhece a variante.
 */
export const ENGLISH_META_BY_VARIANT: Record<
  "UK" | "US",
  { label: string; flag: string; countryCode: string }
> = {
  UK: { label: "English (UK)", flag: "🇬🇧", countryCode: "gb" },
  US: { label: "English (US)", flag: "🇺🇸", countryCode: "us" },
};

/** Os dados de cada língua da interface, indexados pelo código da língua. */
export const LANGUAGE_META: Record<
  NativeLanguage,
  {
    label: string;
    argos: string;
    tts: string;
    flag: string;
    countryCode: string;
  }
> = {
  en: {
    label: ENGLISH_META_BY_VARIANT.UK.label,
    argos: "en",
    tts: "en",
    flag: ENGLISH_META_BY_VARIANT.UK.flag,
    countryCode: ENGLISH_META_BY_VARIANT.UK.countryCode,
  },
  "pt-PT": {
    label: "Português (PT)",
    argos: "pt",
    tts: "pt-PT",
    flag: "🇵🇹",
    countryCode: "pt",
  },
  "pt-BR": {
    label: "Português (BR)",
    argos: "pt",
    tts: "pt-BR",
    flag: "🇧🇷",
    countryCode: "br",
  },
  es: {
    label: "Español",
    argos: "es",
    tts: "es",
    flag: "🇪🇸",
    countryCode: "es",
  },
};

/**
 * Línguas oferecidas para a **interface**, pela ordem em que aparecem no
 * selector. Acompanha `UserProfile.UI_LANGUAGE_CHOICES` no servidor.
 */
export const UI_LANGUAGE_IDS: NativeLanguage[] = ["en", "pt-PT", "pt-BR", "es"];

/**
 * Línguas oferecidas como **maternas**, pela ordem em que aparecem. Sem
 * inglês: é a língua que se aprende, e o motor de tradução não tem par
 * inglês → inglês. Acompanha `UserProfile.NATIVE_LANGUAGE_CHOICES`.
 */
export const NATIVE_LANGUAGE_IDS: NativeLanguage[] = ["pt-PT", "pt-BR", "es"];
