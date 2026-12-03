/**
 * src/i18n/onboarding/english_variant.ts
 *
 * Textos do passo de escolha da variante do inglês (EnglishVariant.tsx).
 */
import type { SupportedLanguage } from "../language";

/** Chave de tradução → texto em cada língua da interface. */
export const onboardingEnglishVariantTranslations: Record<string, Record<SupportedLanguage, string>> = {
  chooseAccent: {
    "en-GB": "Choose your accent",
    "en-US": "Choose your accent",
    "pt-PT": "Escolhe o teu sotaque",
    "pt-BR": "Escolha seu sotaque",
    es: "Elige tu acento",
  },
  selectVariant: {
    "en-GB": "Select the variant you want to master",
    "en-US": "Select the variant you want to master",
    "pt-PT": "Seleciona a variante que pretendes dominar",
    "pt-BR": "Selecione a variante que você deseja dominar",
    es: "Selecciona la variante que quieras dominar",
  },
  americanEnglishCaption: {
    "en-GB": "As spoken in the United States of America",
    "en-US": "As spoken in the United States of America",
    "pt-PT": "Conforme falado nos Estados Unidos da América",
    "pt-BR": "Conforme falado nos Estados Unidos da América",
    es: "Tal y como se habla en los Estados Unidos de América",
  },
  britishEnglishCaption: {
    "en-GB": "As spoken in the United Kingdom",
    "en-US": "As spoken in the United Kingdom",
    "pt-PT": "Conforme falado no Reino Unido",
    "pt-BR": "Conforme falado no Reino Unido",
    es: "Tal y como se habla en el Reino Unido",
  },
  americanEnglishName: {
    "en-GB": "American English",
    "en-US": "American English",
    "pt-PT": "Inglês americano",
    "pt-BR": "Inglês americano",
    es: "Inglés americano",
  },
  britishEnglishName: {
    "en-GB": "British English",
    "en-US": "British English",
    "pt-PT": "Inglês britânico",
    "pt-BR": "Inglês britânico",
    es: "Inglés británico",
  },
};
