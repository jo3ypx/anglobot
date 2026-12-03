/**
 * src/hooks/chat/progress_check/progressCheckMessages.ts
 *
 * Textos fixos, prompts enviados ao modelo e contexto de lição usados nas
 * mensagens do Progress Check. Só funções puras e constantes.
 *
 * O tom é formativo: os textos não falam em certificação e o período de
 * espera indicado (2 dias) corresponde a PROGRESS_CHECK_COOLDOWN_DAYS no
 * backend.
 */
import type { LessonContext } from "../../../types";
import { getModuleLabel } from "../assessment/assessmentUtils";

/**
 * Regras gerais mostradas antes do primeiro módulo. O modelo recebe-as
 * com a instrução de as reproduzir sem alterações.
 */
export const GENERAL_RULES_PC = [
  "Try to complete the whole progress check in one sitting, without interruptions.",
  "Ensure a stable internet connection.",
  "Remain in fullscreen mode (when activated) for the whole progress check.",
  "Be careful not to exit early (this will end your attempt).",
  "If you do exit, you'll need to wait a short cooldown period (2 days) before trying again.",
];

/**
 * Factos adicionais das regras de cada módulo. São genéricos quando o
 * valor real varia entre exercícios do mesmo módulo (por exemplo, o
 * número de reproduções de áudio permitidas no Listening).
 */
const MODULE_SPECIFIC_FACTS_PC: Record<string, string[]> = {
  listening: [
    "audio play limits can vary by exercise, so check each one's instructions",
    "answers can be reviewed and changed freely within this module before moving on",
  ],
  reading_use_of_english: [
    "read carefully and avoid misspellings — a misspelled answer will not be marked as correct",
    "answers can be reviewed and changed freely within this module before moving on",
  ],
  writing: [
    "read carefully and avoid misspellings",
    "answers can be reviewed and changed freely within this module before moving on",
  ],
  speaking: [
    "take a moment to think before recording your answer",
  ],
};

/**
 * Devolve o módulo que se segue a `current`.
 *
 * @param current Módulo actual.
 * @param moduleOrder Ordem dos módulos do Progress Check.
 * @returns O módulo seguinte, ou null quando `current` é o último ou não
 *   pertence a `moduleOrder`.
 */
export function getNextModulePC(current: string, moduleOrder: string[]): string | null {
  const idx = moduleOrder.indexOf(current);
  if (idx === -1 || idx === moduleOrder.length - 1) return null;
  return moduleOrder[idx + 1];
}

/**
 * Constrói o prompt que pede ao modelo as regras de um módulo, em lista
 * markdown, com a duração e o número de exercícios exactos.
 *
 * @param openingLine Instrução com a primeira linha literal da mensagem.
 * @param mod Módulo a descrever.
 * @param durationMinutes Duração do módulo, em minutos.
 * @param numExercises Número de exercícios do módulo.
 * @param isLastModule true quando é o último módulo, para o modelo não
 *   mencionar módulos seguintes.
 */
export function buildModuleRulesPromptPC(
  openingLine: string,
  mod: string,
  durationMinutes: number,
  numExercises: number,
  isLastModule: boolean,
): string {
  const moduleFacts = MODULE_SPECIFIC_FACTS_PC[mod] ?? [];
  return (
    `${openingLine} Then give the student the rules for the ${getModuleLabel(mod)} module as a markdown list of short bullet points (one per fact below, do not merge or split them). ` +
    "Format requirement: each point MUST be on its own line, starting with '- ' (a hyphen and a space) — standard markdown list syntax. " +
    "Do not put more than one point per line, and do not separate points with '·' or similar characters inside a single paragraph. " +
    `The EXACT facts for this module are: duration = ${durationMinutes} minutes, number of exercises = ${numExercises}. ` +
    "Use these EXACT numbers if you mention duration or exercise count — never invent, estimate, or round different figures. Always say \"exercises\", never \"parts\", when referring to this count. " +
    `Also include these additional facts, each as its own bullet, worded naturally but without changing their meaning: ${moduleFacts.map((f) => `"${f}"`).join("; ")}. ` +
    (isLastModule
      ? "This is the last module of the progress check — do not mention any module after this one. "
      : "") +
    "Be warm and encouraging, like a supportive tutor — never formal or exam-like. No preamble, no self-introduction. Start directly with the opening line, then the list."
  );
}

/** Nome da unidade e contexto de lição usados nas mensagens de um módulo. */
export interface ProgressCheckMessageContext {
  /**
   * Nome da unidade pronto a usar nas mensagens (ex.: "Unit 1 — All about
   * me"), ou string vazia quando não há título nem ordem.
   */
  unitPhrase: string;
  /** Contexto de lição enviado ao modelo com cada prompt. */
  lessonContext: LessonContext;
}

/**
 * Retira o sufixo "— Progress Check" do título da unidade enviado pelo
 * roadmap (`ChatLocationState.lessonName`).
 */
export function stripProgressCheckSuffix(unitLabel: string): string {
  return unitLabel.replace(/\s*—\s*Progress Check\s*$/i, "").trim();
}

/**
 * Constrói o nome da unidade e o contexto de lição de um módulo.
 *
 * O `unitLabel` recebido é o `lessonName` enviado pelo roadmap, que termina
 * em "— Progress Check"; esse sufixo é retirado para não aparecer duplicado
 * nas mensagens.
 *
 * @param unitLabel Título da unidade com o sufixo "— Progress Check".
 * @param unitOrder Número da unidade dentro do nível, se conhecido.
 * @param module Módulo a que as mensagens se referem.
 * @param level Nível CEFR.
 * @param variant Variante do inglês ("UK" ou "US").
 */
export function buildProgressCheckMessageContext(
  unitLabel: string | undefined,
  unitOrder: number | null | undefined,
  module: string,
  level: string,
  variant: string,
): ProgressCheckMessageContext {
  const cleanUnitTitle = stripProgressCheckSuffix(unitLabel ?? "");
  const unitPhrase =
    unitOrder != null && cleanUnitTitle
      ? `Unit ${unitOrder} — ${cleanUnitTitle}`
      : cleanUnitTitle || (unitOrder != null ? `Unit ${unitOrder}` : "");

  const lessonContext: LessonContext = {
    unitTitle: unitPhrase
      ? `${unitPhrase} Progress Check — ${getModuleLabel(module)}`
      : `Progress Check — ${getModuleLabel(module)}`,
    topic: "Progress Check",
    cefr: level as LessonContext["cefr"],
    variant: variant as "UK" | "US",
  };

  return { unitPhrase, lessonContext };
}
