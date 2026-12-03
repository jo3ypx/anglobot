/**
 * src/i18n/onboarding/native_language.ts
 *
 * Traduções do primeiro ecrã do onboarding (NativeLanguage.tsx): modal de
 * escolha entre manter a app em inglês ou mudar para a língua nativa
 * escolhida.
 *
 * chooseNativeLanguage é o título do ecrã (NativeLanguage.tsx, com a classe
 * .onboarding-title partilhada com o resto do onboarding).
 */
import type { SupportedLanguage } from "../language";

/** Textos do primeiro ecrã do onboarding e do modal de escolha da língua da app. */
export const onboardingNativeLanguageTranslations: Record<string, Record<SupportedLanguage, string>> = {
  chooseNativeLanguage: {
    "en-GB": "Choose your native language",
    "en-US": "Choose your native language",
    "pt-PT": "Escolhe a tua língua nativa",
    "pt-BR": "Escolha a sua língua nativa",
    es: "Elige tu lengua materna",
  },
  languagePreference: {
    "en-GB": "Language preference",
    "en-US": "Language preference",
    "pt-PT": "Preferência de idioma",
    "pt-BR": "Preferência de idioma",
    es: "Preferencia de idioma",
  },
  languagePreferenceBody: {
    "en-GB": "Would you like to keep the app in English or switch to",
    "en-US": "Would you like to keep the app in English or switch to",
    "pt-PT": "Gostaria de manter a aplicação em inglês ou mudar para",
    "pt-BR": "Você prefere manter o aplicativo em inglês ou mudar para",
    es: "¿Quieres dejar la aplicación en inglés o cambiar a",
  },
  // Heading sr-only acima da lista de botões de língua.
  availableNativeLanguagesHeading: {
    "en-GB": "Available native languages",
    "en-US": "Available native languages",
    "pt-PT": "Idiomas nativos disponíveis",
    "pt-BR": "Idiomas nativos disponíveis",
    es: "Idiomas nativos disponibles",
  },
  keepEnglish: {
    "en-GB": "Keep English",
    "en-US": "Keep English",
    "pt-PT": "Manter o inglês",
    "pt-BR": "Manter o inglês",
    es: "Mantener inglés",
  },
  switchTo: {
    "en-GB": "Switch to",
    "en-US": "Switch to",
    "pt-PT": "Mudar para",
    "pt-BR": "Mudar para",
    es: "Cambiar a",
  },
};
