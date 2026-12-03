/**
 * src/hooks/chat/exam/examMessages.ts
 *
 * Textos fixos, prompts enviados ao modelo e contexto de lição usados nas
 * mensagens do exame de nível. Só funções puras e constantes.
 */
import type { LessonContext } from "../../../types";
import { MODULE_ORDER } from "../../../lib/examDurations";
import { getModuleLabel } from "../assessment/assessmentUtils";

/**
 * Regras gerais mostradas antes do primeiro módulo. São o texto em inglês
 * de examChecklistItem1 a examChecklistItem5 (i18n/dashboard/lessons/lessons.ts),
 * a lista do modal "Before You Begin". O modelo recebe-as com a instrução
 * de as reproduzir sem alterações.
 */
export const GENERAL_RULES = [
  "Make sure you can commit to the full exam duration in one sitting, without interruptions.",
  "Ensure a stable internet connection.",
  "Remain in fullscreen mode (when activated) for the entire exam.",
  "Be careful not to exit the exam for any reason (as it will automatically end your attempt).",
  "Bear in mind that, after exiting the exam, you must wait for the cooldown period (7 days) to end before attempting the exam again.",
];

/**
 * Factos adicionais das regras de cada módulo, além da duração e do
 * número de exercícios.
 *
 * A tabela é indexada só pelo módulo, e por isso cada facto tem de ser
 * verdadeiro nos seis níveis: a forma das tarefas de escrita muda de nível
 * para nível (load_exam_exercises.py substitui o par por omissão em todos
 * menos o C2) e fica pelo que o enunciado de cada exercício diz.
 */
const MODULE_SPECIFIC_FACTS: Record<string, string[]> = {
  listening: [
    "each audio can only be played twice per exercise",
    "answers can be reviewed and changed freely within this module before submitting",
  ],
  reading_use_of_english: [
    "read carefully and avoid misspellings — a misspelled answer will not be marked as correct",
    "for some questions, more than one answer may be accepted",
    "answers can be reviewed and changed freely within this module before submitting",
  ],
  writing: [
    "each exercise states the kind of text to write — follow its instructions and write in that style",
    "read carefully and avoid misspellings",
    "answers can be reviewed and changed freely within this module before submitting",
  ],
  speaking: [
    "each exercise has its own time limit and locks automatically",
    "once you move on to the next question, you cannot go back and re-record your answer",
  ],
};

/**
 * Devolve o módulo que se segue a `current` na ordem do exame.
 *
 * @returns O módulo seguinte, ou null quando `current` é o último ou não
 *   pertence a MODULE_ORDER.
 */
export function getNextModule(current: string): string | null {
  const idx = MODULE_ORDER.indexOf(current);
  if (idx === -1 || idx === MODULE_ORDER.length - 1) return null;
  return MODULE_ORDER[idx + 1];
}

/**
 * Constrói o prompt que pede ao modelo as regras de um módulo, em lista
 * markdown, com a duração e o número de exercícios exactos.
 *
 * @param openingLine Instrução com a primeira linha literal da mensagem.
 * @param level Nível CEFR do exame.
 * @param mod Módulo a descrever.
 * @param durationMinutes Duração do módulo, em minutos.
 * @param numParts Número de exercícios do módulo.
 * @param isLastModule true quando é o último módulo, para o modelo não
 *   mencionar módulos seguintes.
 */
export function buildModuleRulesPrompt(
  openingLine: string,
  level: string,
  mod: string,
  durationMinutes: number,
  numParts: number,
  isLastModule: boolean,
): string {
  const moduleFacts = MODULE_SPECIFIC_FACTS[mod] ?? [];
  return (
    `${openingLine} Then give the candidate the rules for the ${level} ${getModuleLabel(mod)} module as a markdown list of short bullet points (one per fact below, do not merge or split them). ` +
    "Format requirement: each point MUST be on its own line, starting with '- ' (a hyphen and a space) — standard markdown list syntax. " +
    "Do not put more than one point per line, and do not separate points with '·' or similar characters inside a single paragraph. " +
    `The EXACT facts for this module are: duration = ${durationMinutes} minutes, number of exercises = ${numParts}. ` +
    "Use these EXACT numbers if you mention duration or exercise count — never invent, estimate, or round different figures. Always say \"exercises\", never \"parts\", when referring to this count. " +
    `Also include these additional facts, each as its own bullet, worded naturally but without changing their meaning: ${moduleFacts.map((f) => `"${f}"`).join("; ")}. ` +
    (isLastModule
      ? "This is the last module of the exam — do not mention any module after this one. "
      : "") +
    "Be formal but friendly. No preamble, no self-introduction. Start directly with the opening line, then the list."
  );
}

/**
 * Constrói o contexto de lição de um módulo do exame, enviado ao modelo com
 * cada prompt e usado pelo cabeçalho do chat.
 *
 * @param level Nível CEFR do exame.
 * @param variant Variante do inglês ("UK" ou "US").
 * @param mod Módulo actual.
 * @param examContext Dados do módulo: antes de existir sessão, só módulo,
 *   nível e variante; depois, o `lesson_context` de /api/exam/start/, com a
 *   sessão e os exercícios.
 */
export function buildExamLessonContext(
  level: string,
  variant: string,
  mod: string,
  examContext: LessonContext["examContext"],
): LessonContext {
  return {
    unitTitle: `${level} Level Exam — ${getModuleLabel(mod)}`,
    topic: "Level Exam",
    cefr: level as LessonContext["cefr"],
    variant: variant as "UK" | "US",
    grammarPoints: [],
    vocabularyItems: [],
    exerciseTypes: [],
    examContext,
  };
}
