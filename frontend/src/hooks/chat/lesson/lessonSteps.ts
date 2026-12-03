/**
 * src/hooks/chat/lesson/lessonSteps.ts
 *
 * Os steps de uma lição: a ordem, os steps da unidade e os concluídos, o
 * estado de cada um na barra de progresso e o step seguinte. Funções puras,
 * sem estado React.
 */

/**
 * Ordem pedagógica dos steps de uma unidade. Depois do último step vem o
 * Progress Check (ver handleLessonComplete).
 *
 * É a **única cópia** desta ordem fora do servidor, e tem de ficar cópia: isto
 * corre no browser e não tem como importar de Python. Do outro lado há uma
 * lista só — `LESSON_STEP_ORDER` em `api/models/lesson/lesson_content.py` —,
 * de onde os quatro sítios do servidor a importam. **Mudar a ordem é mudar os
 * dois sítios**, e é o teste desta lista (`src/tests/lessonSteps.test.ts`) que
 * prende este lado.
 */
export const LESSON_STEPS = [
  "lesson_intro",
  "vocabulary",
  "grammar_in_context",
  "reading",
  "listening",
  "speaking",
  "writing",
];

/** Estado de um step na barra de progresso da unidade. */
interface LessonStepState {
  /** Identificador do step dentro da unidade. */
  id: string;
  /** true quando o step já foi concluído. */
  completed: boolean;
  /** Step aberto neste chat (pode estar concluído, numa revisão). */
  current: boolean;
  /** Ainda não pode ser aberto: há um step anterior por concluir. */
  locked: boolean;
}

/**
 * Steps da unidade a partir da lista do servidor (CurriculumUnit.data["steps"],
 * GET /api/roadmap/unit/<id>/): só os nomes conhecidos de LESSON_STEPS, pela
 * ordem recebida e sem repetidos. Uma lista inválida dá uma lista vazia (a
 * unidade não tem steps).
 */
export function unitStepIds(serverSteps: unknown): string[] {
  if (!Array.isArray(serverSteps)) return [];
  return serverSteps.filter(
    (step, index): step is string =>
      typeof step === "string" && LESSON_STEPS.includes(step) && serverSteps.indexOf(step) === index,
  );
}

/**
 * Steps concluídos da unidade `unitId`, a partir de UserProgress.completed_steps
 * (GET /api/progress/), onde cada entrada é "<unidade>:<step>". Entradas de
 * outras unidades ou noutro formato são ignoradas.
 */
export function unitCompletedStepIds(serverCompletedSteps: unknown, unitId: string): string[] {
  if (!Array.isArray(serverCompletedSteps) || !unitId) return [];
  const prefix = `${unitId}:`;
  const ids: string[] = [];
  for (const entry of serverCompletedSteps) {
    if (typeof entry !== "string" || !entry.startsWith(prefix)) continue;
    const stepId = entry.slice(prefix.length);
    if (stepId && !ids.includes(stepId)) ids.push(stepId);
  }
  return ids;
}

/**
 * Estado de cada step da unidade para a barra de progresso: concluído, actual
 * e bloqueado. Um step não concluído fica bloqueado quando algum step anterior
 * ainda não está concluído; o step actual nunca aparece bloqueado.
 */
export function lessonStepStates(
  steps: string[],
  completedStepIds: string[],
  activeStepId: string | null,
): LessonStepState[] {
  let earlierIncomplete = false;
  return steps.map((id) => {
    const completed = completedStepIds.includes(id);
    const current = id === activeStepId;
    const state = { id, completed, current, locked: !completed && !current && earlierIncomplete };
    if (!completed) earlierIncomplete = true;
    return state;
  });
}

/**
 * Step que se segue a `activeStepId` na unidade, ou "progress_check" depois
 * do último. Um step que não está na lista também leva ao Progress Check.
 * Numa unidade em construção (`underConstruction`), depois do último step que
 * já existe não há nada: null (o que vem a seguir está a ser preparado).
 */
export function nextLessonStepId(
  steps: string[],
  activeStepId: string,
  underConstruction = false,
): string | null {
  const index = steps.indexOf(activeStepId);
  if (index !== -1 && index < steps.length - 1) return steps[index + 1];
  return underConstruction ? null : "progress_check";
}
