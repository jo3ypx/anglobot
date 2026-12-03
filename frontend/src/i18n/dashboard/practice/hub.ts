/**
 * src/i18n/dashboard/practice/hub.ts
 *
 * Traduções da página principal de Practice (Practice.tsx): título, descrição e
 * o texto de cada cartão que a lista. A página de destino de cada cartão tem o
 * seu próprio ficheiro.
 */
import type { SupportedLanguage } from "../../language";

/** Título, descrição e cartões da página principal do Practice. */
export const practiceHubTranslations: Record<
  string,
  Record<SupportedLanguage, string>
> = {
  practiceDesc: {
    "en-GB": "Keep practicing to reach your goals and master the language!",
    "en-US": "Keep practicing to reach your goals and master the language!",
    "pt-PT": "Continua a praticar para atingires os teus objetivos e dominares a língua!",
    "pt-BR": "Continue praticando para atingir seus objetivos e dominar o idioma!",
    es: "¡Sigue practicando para alcanzar tus metas y dominar el idioma!",
  },
  chatFreely: {
    "en-GB": "Chat freely with AngloBot",
    "en-US": "Chat freely with AngloBot",
    "pt-PT": "Conversa livremente com o AngloBot",
    "pt-BR": "Converse livremente com o AngloBot",
    es: "Chatea libremente con AngloBot",
  },
  chatFreelyDesc: {
    "en-GB": "Talk about anything you want!",
    "en-US": "Talk about anything you want!",
    "pt-PT": "Fala sobre o que quiseres!",
    "pt-BR": "Fale sobre o que quiser!",
    es: "¡Habla sobre lo que quieras!",
  },
  wordOfTheDayDesc: {
    "en-GB": "Expand your vocabulary daily",
    "en-US": "Expand your vocabulary daily",
    "pt-PT": "Aumenta o teu vocabulário todos os dias",
    "pt-BR": "Expanda seu vocabulário diariamente",
    es: "Amplía tu vocabulario diariamente",
  },
  myGrammarDesc: {
    "en-GB": "Extra grammar exercises on what you've covered so far",
    "en-US": "Extra grammar exercises on what you've covered so far",
    "pt-PT": "Exercícios gramaticais adicionais sobre o que já estudaste até agora",
    "pt-BR": "Exercícios gramaticais adicionais sobre o que você já aprendeu até agora",
    es: "Ejercicios gramaticales adicionales sobre lo que has estudiado hasta ahora",
  },
  myVocabularyDesc: {
    "en-GB": "Extra vocabulary exercises on what you've covered so far",
    "en-US": "Extra vocabulary exercises on what you've covered so far",
    "pt-PT": "Exercícios de vocabulário adicionais sobre o que já estudaste até agora",
    "pt-BR": "Exercícios de vocabulário adicionais sobre o que você já aprendeu até agora",
    es: "Ejercicios adicionales de vocabulario sobre lo que has estudiado hasta ahora",
  },
  myWritingDesc: {
    "en-GB": "Extra writing exercises on what you've covered so far",
    "en-US": "Extra writing exercises on what you've covered so far",
    "pt-PT": "Exercícios adicionais de escrita sobre o que já abordaste até agora",
    "pt-BR": "Exercícios adicionais de escrita sobre o que você já estudou até agora",
    es: "Ejercicios adicionales de expresión escrita sobre lo que has estudiado hasta ahora",
  },
  mySpeakingDesc: {
    "en-GB": "Extra speaking exercises on what you've covered so far",
    "en-US": "Extra speaking exercises on what you've covered so far",
    "pt-PT": "Exercícios adicionais de expressão oral sobre o que já abordaste até agora",
    "pt-BR": "Exercícios adicionais de conversação sobre o que você já aprendeu até agora",
    es: "Ejercicios adicionales de expresión oral sobre lo que has estudiado hasta ahora",
  },
  myListeningDesc: {
    "en-GB": "Extra listening exercises on what you've covered so far",
    "en-US": "Extra listening exercises on what you've covered so far",
    "pt-PT": "Exercícios adicionais de compreensão oral sobre o que já abordaste até agora",
    "pt-BR": "Exercícios adicionais de compreensão auditiva sobre o que você já estudou até agora",
    es: "Ejercicios adicionales de comprensión auditiva sobre lo que has estudiado hasta ahora",
  },
  myReadingDesc: {
    "en-GB": "Extra reading exercises on what you've covered so far",
    "en-US": "Extra reading exercises on what you've covered so far",
    "pt-PT": "Exercícios de leitura complementares sobre o que já abordaste até agora",
    "pt-BR": "Exercícios adicionais de leitura sobre o que você já estudou até agora",
    es: "Ejercicios de lectura complementarios sobre lo que has estudiado hasta ahora",
  },
};
