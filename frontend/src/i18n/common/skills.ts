/**
 * src/i18n/common/skills.ts
 *
 * Os nomes das competências e dos steps de uma lição (Vocabulary,
 * Grammar in context, Reading, ...). Ficam aqui, e não na área do chat,
 * porque o roadmap, o Practice, os cartões de step e o `lib/` mostram os
 * mesmos nomes.
 */
import type { SupportedLanguage } from "../language";

/** Nomes das competências e dos steps de uma lição. */
export const skillNameTranslations: Record<string, Record<SupportedLanguage, string>> = {
  grammar: {
    "en-GB": "Grammar",
    "en-US": "Grammar",
    "pt-PT": "Gramática",
    "pt-BR": "Gramática",
    es: "Gramática",
  },
  lessonIntro: {
    "en-GB": "Introduction",
    "en-US": "Introduction",
    "pt-PT": "Introdução",
    "pt-BR": "Introdução",
    es: "Introducción",
  },
  listening: {
    "en-GB": "Listening",
    "en-US": "Listening",
    "pt-PT": "Compreensão oral",
    "pt-BR": "Compreensão oral",
    es: "Comprensión auditiva",
  },
  progressCheck: {
    "en-GB": "Progress check",
    "en-US": "Progress check",
    "pt-PT": "Avaliação de progresso",
    "pt-BR": "Avaliação de progresso",
    es: "Evaluación de progreso",
  },
  reading: {
    "en-GB": "Reading",
    "en-US": "Reading",
    "pt-PT": "Leitura",
    "pt-BR": "Leitura",
    es: "Lectura",
  },
  readingUseOfEnglish: {
    "en-GB": "Reading & Use of English",
    "en-US": "Reading & Use of English",
    "pt-PT": "Leitura e Uso da Língua",
    "pt-BR": "Leitura e Uso da Língua",
    es: "Lectura y Uso del Inglés",
  },
  speaking: {
    "en-GB": "Speaking",
    "en-US": "Speaking",
    "pt-PT": "Fala",
    "pt-BR": "Fala",
    es: "Habla",
  },
  vocabulary: {
    "en-GB": "Vocabulary",
    "en-US": "Vocabulary",
    "pt-PT": "Vocabulário",
    "pt-BR": "Vocabulário",
    es: "Vocabulario",
  },
  writing: {
    "en-GB": "Writing",
    "en-US": "Writing",
    "pt-PT": "Escrita",
    "pt-BR": "Escrita",
    es: "Escritura",
  },
  levelExamSuffix: {
    "en-GB": "Level exam",
    "en-US": "Level exam",
    "pt-PT": "Exame de nível",
    "pt-BR": "Exame de nível",
    es: "Examen de nivel",
  },
};
