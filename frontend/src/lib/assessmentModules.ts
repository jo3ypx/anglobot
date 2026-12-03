/**
 * src/lib/assessmentModules.ts
 *
 * Chave de tradução do nome de cada módulo das avaliações (exame de nível e
 * Progress Check), indexada pelo identificador do módulo que vem do backend.
 * Os prompts do LLM usam os nomes em inglês de `getModuleLabel`
 * (hooks/chat/assessment/assessmentUtils.ts).
 */

/**
 * Identificador do módulo tal como o backend o envia, para a chave de
 * i18n/common/skills.ts que dá o nome a mostrar. Só `reading_use_of_english`
 * muda de forma; os outros três têm o mesmo nome dos dois lados.
 */
export const MODULE_LABEL_KEYS: Record<string, string> = {
  listening: "listening",
  reading_use_of_english: "readingUseOfEnglish",
  writing: "writing",
  speaking: "speaking",
};
