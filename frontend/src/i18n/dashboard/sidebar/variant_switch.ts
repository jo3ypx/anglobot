/**
 * src/i18n/dashboard/sidebar/variant_switch.ts
 *
 * Traduções do seletor de variante UK/US na sidebar e do modal que esse
 * seletor abre (VariantSwitchModal.tsx): é a mesma funcionalidade, por isso
 * fica no mesmo ficheiro.
 */
import type { SupportedLanguage } from "../../language";

/** Textos do seletor de variante UK/US da sidebar e do modal que ele abre. */
export const sidebarVariantSwitchTranslations: Record<
  string,
  Record<SupportedLanguage, string>
> = {
  englishVariantLabel: {
    "en-GB": "English Variant",
    "en-US": "English Variant",
    "pt-PT": "Variante de inglês",
    "pt-BR": "Variante de inglês",
    es: "Variante de inglés",
  },
  switchVariantBody: {
    "en-GB": "Your progress will be restored from where you left off",
    "en-US": "Your progress will be restored from where you left off",
    "pt-PT": "O teu progresso será recuperado a partir do ponto em que paraste",
    "pt-BR": "Seu progresso será recuperado a partir do ponto em que você parou",
    es: "Tu progreso se recuperará desde donde lo dejaste",
  },
  switchToBritishTitle: {
    "en-GB": "Switch to British English?",
    "en-US": "Switch to British English?",
    "pt-PT": "Mudar para inglês britânico?",
    "pt-BR": "Mudar para inglês britânico?",
    es: "¿Cambiar a inglés británico?",
  },
  switchToAmericanTitle: {
    "en-GB": "Switch to American English?",
    "en-US": "Switch to American English?",
    "pt-PT": "Mudar para inglês americano?",
    "pt-BR": "Mudar para inglês americano?",
    es: "¿Cambiar a inglés americano?",
  },
  switchingToBritish: {
    "en-GB": "Switching to British English...",
    "en-US": "Switching to British English...",
    "pt-PT": "A mudar para inglês britânico...",
    "pt-BR": "Mudando para inglês britânico...",
    es: "Cambiando a inglés británico...",
  },
  switchingToAmerican: {
    "en-GB": "Switching to American English...",
    "en-US": "Switching to American English...",
    "pt-PT": "A mudar para inglês americano...",
    "pt-BR": "Mudando para inglês americano...",
    es: "Cambiando a inglés americano...",
  },
  chooseBritishVoiceTitle: {
    "en-GB": "Choose your voice - British English",
    "en-US": "Choose your voice - British English",
    "pt-PT": "Escolhe a tua voz - Inglês britânico",
    "pt-BR": "Escolha sua voz - Inglês britânico",
    es: "Elige tu voz - Inglés británico",
  },
  chooseAmericanVoiceTitle: {
    "en-GB": "Choose your voice - American English",
    "en-US": "Choose your voice - American English",
    "pt-PT": "Escolhe a tua voz - Inglês americano",
    "pt-BR": "Escolha sua voz - Inglês americano",
    es: "Elige tu voz - Inglés americano",
  },
  britishVoiceBody: {
    "en-GB": "This voice will be used for all British English lessons",
    "en-US": "This voice will be used for all British English lessons",
    "pt-PT": "Esta voz será utilizada em todas as lições de inglês britânico",
    "pt-BR": "Essa voz será usada em todas as lições de inglês britânico",
    es: "Esta voz se utilizará en todas las lecciones de inglés británico",
  },
  americanVoiceBody: {
    "en-GB": "This voice will be used for all American English lessons",
    "en-US": "This voice will be used for all American English lessons",
    "pt-PT": "Esta voz será utilizada em todas as lições de inglês americano",
    "pt-BR": "Essa voz será usada em todas as lições de inglês americano",
    es: "Esta voz se utilizará en todas las lecciones de inglés americano",
  },
  startBritishEnglish: {
    "en-GB": "Start British English",
    "en-US": "Start British English",
    "pt-PT": "Começar inglês britânico",
    "pt-BR": "Começar inglês britânico",
    es: "Empezar inglés británico",
  },
  startAmericanEnglish: {
    "en-GB": "Start American English",
    "en-US": "Start American English",
    "pt-PT": "Começar inglês americano",
    "pt-BR": "Começar inglês americano",
    es: "Empezar inglés americano",
  },
  variantSwitchFailed: {
    "en-GB": "The change could not be saved. Check your connection and try again",
    "en-US": "The change could not be saved. Check your connection and try again",
    "pt-PT": "Não foi possível guardar a alteração. Verifica a tua ligação e tenta novamente",
    "pt-BR": "Não foi possível salvar a alteração. Verifique sua conexão e tente novamente",
    es: "No se ha podido guardar el cambio. Comprueba tu conexión e inténtalo de nuevo",
  },
};
