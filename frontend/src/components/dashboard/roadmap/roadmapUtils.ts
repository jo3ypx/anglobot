/**
 * src/components/dashboard/roadmap/roadmapUtils.ts
 *
 * Constantes e funções puras do roadmap de lições: configuração de cada step
 * (cor, chaves de tradução), estado de cada step e do Progress Check, o ponto a
 * partir do qual um nível está em construção, e que gavetas estão abertas.
 */

import type { RoadmapUnit } from "../../../hooks/dashboard/roadmap/useRoadmap";

/* ─── STEPS ─────────────────────────────────────────────────────────────────── */

/** Estado de um step no roadmap: concluído, o que está a decorrer, ou trancado. */
export type StepStatus = "completed" | "current" | "locked";

// Id do elemento do step actual, usado por RoadmapPath.tsx (atribui o id) e
// Lessons.tsx (scroll até ele). É um id de DOM em vez de um ref porque o ref
// condicional num array de elementos construído à mão fazia a regra
// react-hooks/refs dar um falso positivo.
export const CURRENT_ANCHOR_ID = "roadmap-current-anchor";

/* ─── STEP CONFIG ────────────────────────────────────────────────────────────── */

/** Cores e chaves de tradução de um step. */
export interface StepConfig {
  /** Chave do rótulo curto, por cima do título do cartão. */
  labelKey: string;
  /** Classe da cor do texto do step (ex.: "text-cyan-400"). */
  color: string;
  /**
   * Classe do fundo do medalhão do step, com a opacidade já incluída
   * (ex.: "bg-cyan-500/20").
   *
   * A opacidade vai escrita aqui e não é juntada no sítio onde a classe é
   * usada: o Tailwind procura nomes de classe inteiros no texto dos
   * ficheiros, e um nome montado em tempo de execução não chega à folha de
   * estilo. O medalhão ficava sem fundo em todos os steps cuja classe não
   * aparecesse escrita noutro lado.
   */
  bgSoft: string;
  /** Chave da descrição do step, por baixo do título. */
  descriptionKey: string;
}

/** Configuração de cada step, pela ordem em que aparecem numa unidade. */
export const STEP_CONFIG: Record<string, StepConfig> = {
  // Um step sem entrada aqui não aparece no roadmap (StepCard devolve null).
  lesson_intro: {
    labelKey: "lessonIntro",
    color: "text-cyan-400",
    bgSoft: "bg-cyan-500/20",
    descriptionKey: "lessonIntroStepDesc",
  },
  vocabulary: {
    labelKey: "vocabulary",
    color: "text-amber-400",
    bgSoft: "bg-amber-500/20",
    descriptionKey: "vocabularyStepDesc",
  },
  grammar_in_context: {
    labelKey: "grammar",
    color: "text-violet-400",
    bgSoft: "bg-violet-500/20",
    descriptionKey: "grammarStepDesc",
  },
  reading: {
    labelKey: "reading",
    color: "text-emerald-400",
    bgSoft: "bg-emerald-500/20",
    descriptionKey: "readingStepDesc",
  },
  listening: {
    labelKey: "listening",
    color: "text-blue-400",
    bgSoft: "bg-blue-500/20",
    descriptionKey: "listeningStepDesc",
  },
  speaking: {
    labelKey: "speaking",
    color: "text-pink-400",
    bgSoft: "bg-pink-500/20",
    descriptionKey: "speakingStepDesc",
  },
  writing: {
    labelKey: "writing",
    color: "text-orange-400",
    bgSoft: "bg-orange-500/20",
    descriptionKey: "writingStepDesc",
  },
};

/* ─── HELPERS ────────────────────────────────────────────────────────────────── */

/**
 * O step está em `completed_steps`? A chave é sempre "<unidade>:<step>", a que
 * o servidor grava (completion.py, progress_update). Um "vocabulary" sozinho
 * não conta: marcaria o step em todas as unidades.
 */
export function stepIsCompleted(
  completedSteps: string[],
  unitId: string,
  stepId: string,
): boolean {
  return completedSteps.includes(`${unitId}:${stepId}`);
}

/** Steps da unidade (CurriculumUnit.data["steps"]); vazio numa unidade sem steps. */
export function getUnitSteps(unit: RoadmapUnit): string[] {
  return unit.steps ?? [];
}

// Estado de um step da unidade: bloqueado, concluído ou actual, a partir do
// estado da unidade, dos steps concluídos e do step actual.
export function getStepStatus(
  unit: RoadmapUnit,
  stepIndex: number,
  completedSteps: string[],
  currentUnitId: string | null,
  currentStepId: string,
): StepStatus {
  const steps = getUnitSteps(unit);
  const step = steps[stepIndex];

  if (unit.lock_status === "locked") return "locked";
  if (unit.lock_status === "completed") return "completed";
  if (stepIsCompleted(completedSteps, unit.id, step)) return "completed";

  const isCurrentUnit = unit.id === currentUnitId;
  if (!isCurrentUnit) return "locked";

  const currentIndex = steps.indexOf(currentStepId);
  const safeCurrentIndex = currentIndex >= 0 ? currentIndex : 0;

  if (stepIndex < safeCurrentIndex) return "completed";
  if (stepIndex === safeCurrentIndex) return "current";
  return "locked";
}

// Estado do Progress Check da unidade: concluído quando está em
// completed_steps ou a unidade está concluída; actual só na unidade actual, com
// os steps todos concluídos ou quando é o step actual — a mesma regra com que o
// servidor deixa começar (services/progress_check/eligibility.py).
export function getProgressCheckStatus(
  unit: RoadmapUnit,
  completedSteps: string[],
  currentUnitId: string | null,
  currentStepId: string,
): StepStatus {
  if (unit.lock_status === "locked") return "locked";
  if (stepIsCompleted(completedSteps, unit.id, "progress_check"))
    return "completed";
  if (unit.lock_status === "completed") return "completed";

  if (unit.id !== currentUnitId) return "locked";
  const steps = getUnitSteps(unit);
  const allUnitStepsCompleted =
    steps.length > 0 && steps.every((step) => stepIsCompleted(completedSteps, unit.id, step));

  if (allUnitStepsCompleted || currentStepId === "progress_check") {
    return "current";
  }
  return "locked";
}

/* ─── O QUE ESTÁ ABERTO ──────────────────────────────────────────────────────── */

/**
 * O nível está expandido?
 *
 * **O actual está sempre aberto; os outros nascem fechados.** A regra de antes
 * abria também o anterior e todos os que tivessem uma unidade por acabar — e
 * como quem avança deixa unidades por fechar atrás de si, uma conta com seis
 * níveis abria quase todos ao mesmo tempo. É a mesma regra das listas do
 * Perfil: aberto só onde o aluno vai.
 *
 * @param levelId       Id do nível.
 * @param levelIndex    Posição dele na lista.
 * @param totalLevels   Quantos níveis o roadmap tem; o actual é o último.
 * @param manualToggles O que o aluno abriu ou fechou à mão, por id de nível.
 */
export function levelIsExpanded(
  levelId: string,
  levelIndex: number,
  totalLevels: number,
  manualToggles: Record<string, boolean>,
): boolean {
  if (levelIndex === totalLevels - 1) return true;
  return manualToggles[levelId] ?? false;
}

/**
 * A gaveta da unidade está aberta?
 *
 * **A unidade actual está sempre aberta**, e é por isso que ela não colapsa: é
 * nela que vive a âncora do step actual, e um elemento com `hidden` não tem
 * posição no ecrã para o botão de voltar à lição fazer scroll até lá.
 *
 * **Uma unidade em construção também está sempre aberta**, porque não é gaveta
 * nenhuma: mostra os cartões que tem e o blur a seguir, que é o que explica o
 * percurso acabar ali.
 *
 * @param unitId            Id da unidade.
 * @param currentUnitId     A unidade onde o aluno vai; null com o percurso feito.
 * @param underConstruction A unidade está em construção.
 * @param unitToggles       O que o aluno abriu ou fechou à mão, por id de unidade.
 */
export function unitIsOpen(
  unitId: string,
  currentUnitId: string | null,
  underConstruction: boolean,
  unitToggles: Record<string, boolean>,
): boolean {
  if (underConstruction) return true;
  if (unitId === currentUnitId) return true;
  return unitToggles[unitId] ?? false;
}
