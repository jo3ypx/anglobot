/**
 * src/i18n/dashboard/practice/word_of_the_day.ts
 *
 * Textos do cartão "Word of the Day" (WordOfTheDay.tsx e WordEntry.tsx): a
 * palavra, a barra de acções e as palavras guardadas.
 */
import type { SupportedLanguage } from "../../language";

/** Textos da palavra do dia, da sua barra de acções e das palavras guardadas. */
export const practiceWordOfTheDayTranslations: Record<
  string,
  Record<SupportedLanguage, string>
> = {
  wordOfTheDaySubtitle: {
    "en-GB": "Expand your vocabulary daily",
    "en-US": "Expand your vocabulary daily",
    "pt-PT": "Aumenta o teu vocabulário todos os dias",
    "pt-BR": "Expanda seu vocabulário diariamente",
    es: "Amplía tu vocabulario diariamente",
  },
  saveWord: {
    "en-GB": "Save word",
    "en-US": "Save word",
    "pt-PT": "Guardar palavra",
    "pt-BR": "Salvar palavra",
    es: "Guardar palabra",
  },
  savingWord: {
    "en-GB": "Saving word...",
    "en-US": "Saving word...",
    "pt-PT": "A guardar palavra...",
    "pt-BR": "Salvando palavra...",
    es: "Guardando palabra...",
  },
  newWord: {
    "en-GB": "New word",
    "en-US": "New word",
    "pt-PT": "Nova palavra",
    "pt-BR": "Nova palavra",
    es: "Nueva palabra",
  },
  pluralLabel: {
    "en-GB": "plural:",
    "en-US": "plural:",
    "pt-PT": "plural:",
    "pt-BR": "plural:",
    es: "plural:",
  },
  phrasalVerbTag: {
    "en-GB": "phrasal verb",
    "en-US": "phrasal verb",
    "pt-PT": "phrasal verb",
    "pt-BR": "phrasal verb",
    es: "phrasal verb",
  },
  idiomTag: {
    "en-GB": "idiom",
    "en-US": "idiom",
    "pt-PT": "expressão idiomática",
    "pt-BR": "expressão idiomática",
    es: "modismo",
  },
  wordSavedState: {
    "en-GB": "Saved",
    "en-US": "Saved",
    "pt-PT": "Guardada",
    "pt-BR": "Salva",
    es: "Guardada",
  },
  talkAboutWord: {
    "en-GB": "Talk about it",
    "en-US": "Talk about it",
    "pt-PT": "Conversar sobre ela",
    "pt-BR": "Conversar sobre ela",
    es: "Hablar de ella",
  },
  wordOfTheDayFailed: {
    "en-GB": "The word of the day didn't load. Go back and try again",
    "en-US": "The word of the day didn't load. Go back and try again",
    "pt-PT": "A palavra do dia não carregou. Volta atrás e tenta outra vez",
    "pt-BR": "A palavra do dia não carregou. Volte e tente novamente",
    es: "La palabra del día no se cargó. Vuelve e inténtalo de nuevo",
  },
  saveWordFailed: {
    "en-GB": "The word could not be saved. Try again",
    "en-US": "The word could not be saved. Try again",
    "pt-PT": "Não foi possível guardar a palavra. Tenta outra vez",
    "pt-BR": "Não foi possível salvar a palavra. Tente novamente",
    es: "No se pudo guardar la palabra. Inténtalo de nuevo",
  },
  viewWord: {
    "en-GB": "View",
    "en-US": "View",
    "pt-PT": "Ver",
    "pt-BR": "Ver",
    es: "Ver",
  },
  viewWordLabel: {
    "en-GB": "View {word}",
    "en-US": "View {word}",
    "pt-PT": "Ver {word}",
    "pt-BR": "Ver {word}",
    es: "Ver {word}",
  },
  removeWord: {
    "en-GB": "Remove",
    "en-US": "Remove",
    "pt-PT": "Retirar",
    "pt-BR": "Remover",
    es: "Quitar",
  },
  removeWordLabel: {
    "en-GB": "Remove {word}",
    "en-US": "Remove {word}",
    "pt-PT": "Retirar {word}",
    "pt-BR": "Remover {word}",
    es: "Quitar {word}",
  },
  removeWordTitle: {
    "en-GB": "Remove this word?",
    "en-US": "Remove this word?",
    "pt-PT": "Retirar esta palavra?",
    "pt-BR": "Remover esta palavra?",
    es: "¿Quitar esta palabra?",
  },
  removeWordConfirm: {
    "en-GB": "{word} will leave your saved words",
    "en-US": "{word} will leave your saved words",
    "pt-PT": "{word} sai das tuas palavras guardadas",
    "pt-BR": "{word} sai das suas palavras salvas",
    es: "{word} saldrá de tus palabras guardadas",
  },
  removeWordFailed: {
    "en-GB": "The word could not be removed. Try again",
    "en-US": "The word could not be removed. Try again",
    "pt-PT": "Não foi possível retirar a palavra. Tenta outra vez",
    "pt-BR": "Não foi possível remover a palavra. Tente novamente",
    es: "No se pudo quitar la palabra. Inténtalo de nuevo",
  },
};
