/**
 * src/i18n/dashboard/practice/suggestions.ts
 *
 * Traduções do card "Sugerido para Ti" (Suggestions.tsx).
 */
import type { SupportedLanguage } from "../../language";

/** Textos do cartão de sugestões do Practice. */
export const practiceSuggestionsTranslations: Record<
  string,
  Record<SupportedLanguage, string>
> = {
  // A descrição serve os dois estados do painel e o cartão da página da prática,
  // e por isso diz o que o painel lista — exercícios do banco, escolhidos pelo
  // desempenho (selectors/practice/suggestions.py). O estado sem sugestões tem
  // texto próprio no corpo, o noSuggestionsYet.
  suggestedForYouDesc: {
    "en-GB": "Exercises picked from what you've been getting wrong lately",
    "en-US": "Exercises picked from what you've been getting wrong lately",
    "pt-PT": "Exercícios escolhidos a partir do que tens errado ultimamente",
    "pt-BR": "Exercícios escolhidos a partir do que você tem errado ultimamente",
    es: "Ejercicios elegidos según lo que has estado fallando últimamente",
  },
  noSuggestionsYet: {
    "en-GB": "No suggestions yet - practice a bit more first, and check back soon",
    "en-US": "No suggestions yet - practice a bit more first, and check back soon",
    "pt-PT": "Ainda sem sugestões - pratica um pouco mais primeiro e volta em breve",
    "pt-BR": "Ainda sem sugestões - pratique um pouco mais primeiro e volte em breve",
    es: "Todavía sin sugerencias - practica un poco más primero y vuelve pronto",
  },
  noSuggestionsYetTitle: {
    "en-GB": "Nothing to suggest yet",
    "en-US": "Nothing to suggest yet",
    "pt-PT": "Ainda nada para sugerir",
    "pt-BR": "Ainda nada para sugerir",
    es: "Aún no hay nada que sugerir",
  },
  backToPractice: {
    "en-GB": "Back to practice",
    "en-US": "Back to practice",
    "pt-PT": "Voltar à prática",
    "pt-BR": "Voltar para a prática",
    es: "Volver a práctica",
  },
};
