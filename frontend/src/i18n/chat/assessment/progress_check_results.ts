/**
 * src/i18n/chat/assessment/progress_check_results.ts
 *
 * Modal do resultado do Progress Check.
 */
import type { SupportedLanguage } from "../../language";

/** Chave de tradução → texto em cada língua da interface. */
export const progressCheckResultsTranslations: Record<string, Record<SupportedLanguage, string>> = {
  progressCheckPassed: {
    "en-GB": "Progress check passed",
    "en-US": "Progress check passed",
    "pt-PT": "Avaliação de progresso aprovada",
    "pt-BR": "Avaliação de progresso aprovada",
    es: "Evaluación de progreso aprobada",
  },
  almostThere: {
    "en-GB": "Almost there",
    "en-US": "Almost there",
    "pt-PT": "Quase lá",
    "pt-BR": "Quase lá",
    es: "Casi listo",
  },
  progressCheckKeepPractising: {
    "en-GB": "Time to practise this one",
    "en-US": "Time to practice this one",
    "pt-PT": "Isto fica para treinar",
    "pt-BR": "Isto fica para treinar",
    es: "Esto queda para practicar",
  },
  scoreLabel: {
    "en-GB": "Score:",
    "en-US": "Score:",
    "pt-PT": "Pontuação:",
    "pt-BR": "Pontuação:",
    es: "Puntuación:",
  },
  passMarkLabel: {
    "en-GB": "Pass mark:",
    "en-US": "Pass mark:",
    "pt-PT": "Nota mínima:",
    "pt-BR": "Nota mínima:",
    es: "Nota mínima:",
  },
};
