/**
 * src/i18n/common/cefr_levels.ts
 *
 * Nomes descritivos dos níveis CEFR (ver lib/cefrLabels.ts).
 */
import type { SupportedLanguage } from "../language";

/** Chave de tradução → texto em cada língua da interface. */
export const cefrLevelTranslations: Record<string, Record<SupportedLanguage, string>> = {
  cefrStarter: {
    "en-GB": "Starter",
    "en-US": "Starter",
    "pt-PT": "Iniciação",
    "pt-BR": "Iniciante",
    es: "Inicial",
  },
  cefrElementary: {
    "en-GB": "Elementary",
    "en-US": "Elementary",
    "pt-PT": "Elementar",
    "pt-BR": "Elementar",
    es: "Elemental",
  },
  cefrPreIntermediate: {
    "en-GB": "Pre-intermediate",
    "en-US": "Pre-intermediate",
    "pt-PT": "Pré-intermédio",
    "pt-BR": "Pré-intermediário",
    es: "Pre-intermedio",
  },
  cefrUpperIntermediate: {
    "en-GB": "Upper intermediate",
    "en-US": "Upper intermediate",
    "pt-PT": "Intermédio avançado",
    "pt-BR": "Intermediário avançado",
    es: "Intermedio alto",
  },
  cefrAdvanced: {
    "en-GB": "Advanced",
    "en-US": "Advanced",
    "pt-PT": "Avançado",
    "pt-BR": "Avançado",
    es: "Avanzado",
  },
  cefrProficiency: {
    "en-GB": "Proficiency",
    "en-US": "Proficiency",
    "pt-PT": "Proficiência",
    "pt-BR": "Proficiência",
    es: "Dominio",
  },
};
