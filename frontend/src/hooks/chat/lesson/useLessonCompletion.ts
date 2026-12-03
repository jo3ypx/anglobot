/**
 * src/hooks/chat/lesson/useLessonCompletion.ts
 *
 * Progresso da unidade e conclusão de um step de lição.
 *
 * Ao abrir o chat, lê os steps da unidade e se ela está em construção
 * (GET /api/roadmap/unit/<id>/) e os steps já concluídos (GET /api/progress/),
 * para a barra de progresso mostrar o histórico e não só o que se conclui
 * nesta sessão.
 *
 * **O servidor conclui o step**: no fim do guião, o motor das lições marca-o no
 * progresso, com o relatório do fim, e avança o step actual
 * (services/lesson/script/completion.py) — é isso que desbloqueia os
 * exercícios da unidade no Practice. O browser não marca nada: no *Terminar*,
 * relê o progresso (GET /api/progress/), para a barra ficar certa mesmo depois
 * de um refresh, e abre o modal de conclusão.
 */
import { useState, useEffect, useCallback } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { LESSON_STEPS, nextLessonStepId, unitCompletedStepIds, unitStepIds } from "./lessonSteps";
import type { SummaryReport } from "../../../lib/lessonScript";

/** O step cuja conclusão o hook trata. */
export interface LessonCompletionParams {
  /** Step aberto no chat; sem ele não há nada a concluir. */
  activeStepId: string | null;
  /** Unidade a que o step pertence. */
  unitId: string | null;
  /** A variante de inglês da lição. */
  variant: string;
}

/** O progresso da unidade e o modal que aparece no fim do step. */
export interface LessonCompletionReturn {
  /** true depois de o step ter sido dado por concluído no servidor. */
  lessonCompleted: boolean;
  /** Steps da unidade, pela ordem das lições; vazio enquanto a lista do servidor não chega. */
  unitSteps: string[];
  /** Steps concluídos da unidade: os do servidor e os concluídos nesta sessão. */
  completedSteps: string[];
  /** true depois de concluído o step, para mostrar o modal de conclusão. */
  showLessonCompleteModal: boolean;
  /** Texto do modal: o relatório do step, ou uma frase fixa se vier vazio. */
  lessonCompleteReport: SummaryReport | null;
  /** Step anunciado no modal; null quando não há step seguinte. */
  lessonCompleteNextStepId: string | null;
  /** O que vem a seguir na unidade está em construção. */
  lessonCompleteNextUnderConstruction: boolean;
  /** Conclui o step com o relatório já feito pelo código (o resumo do guião). */
  handleLessonComplete: (report: SummaryReport | null) => Promise<void>;
}

/** Conclui o step no servidor e prepara o modal com o que vem a seguir. */
export function useLessonCompletion({
  activeStepId,
  unitId,
  variant,
}: LessonCompletionParams): LessonCompletionReturn {
  const authFetch = useAuthFetch();

  const [lessonCompleted, setLessonCompleted] = useState(false);
  const [unitSteps, setUnitSteps] = useState<string[]>([]);
  const [unitUnderConstruction, setUnitUnderConstruction] = useState(false);
  const [completedSteps, setCompletedSteps] = useState<string[]>([]);

  /** Junta steps concluídos sem repetidos, mantendo a ordem em que chegaram. */
  const addCompletedSteps = useCallback((stepIds: string[]) => {
    if (!stepIds.length) return;
    setCompletedSteps((prev) => {
      const missing = stepIds.filter((id) => !prev.includes(id));
      return missing.length ? [...prev, ...missing] : prev;
    });
  }, []);

  // Steps da unidade e histórico de steps concluídos, lidos do servidor, só num
  // step de lição. Uma falha deixa a lista vazia e só os steps concluídos nesta
  // sessão.
  const isLessonStep = !!activeStepId && LESSON_STEPS.includes(activeStepId);
  useEffect(() => {
    if (!unitId || !isLessonStep) return;
    let cancelled = false;
    const load = async () => {
      try {
        const [unitRes, progressRes] = await Promise.all([
          authFetch(`/api/roadmap/unit/${encodeURIComponent(unitId)}/?variant=${encodeURIComponent(variant)}`),
          authFetch(`/api/progress/?variant=${encodeURIComponent(variant)}`),
        ]);
        const unitData = unitRes.ok ? await unitRes.json().catch(() => null) : null;
        const progressData = progressRes.ok ? await progressRes.json().catch(() => null) : null;
        if (cancelled) return;
        if (unitData) {
          setUnitSteps(unitStepIds(unitData.steps));
          setUnitUnderConstruction(unitData.under_construction === true);
        }
        if (progressData) addCompletedSteps(unitCompletedStepIds(progressData.completed_steps, unitId));
      } catch {
        // Sem resposta: fica só o progresso desta sessão.
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [unitId, variant, isLessonStep, addCompletedSteps, authFetch]);
  const [showLessonCompleteModal, setShowLessonCompleteModal] = useState(false);
  const [lessonCompleteReport, setLessonCompleteReport] = useState<SummaryReport | null>(null);
  const [lessonCompleteNextStepId, setLessonCompleteNextStepId] = useState<string | null>(null);
  const [lessonCompleteNextUnderConstruction, setLessonCompleteNextUnderConstruction] = useState(false);

  /**
   * Conclui o step. Só actua uma vez por montagem (lessonCompleted).
   *
   * Relê os steps concluídos da unidade (o servidor já marcou este) e indica
   * o step seguinte, com a mesma regra do servidor (next_step_id em
   * completion.py): o seguinte nos steps da unidade, ou "progress_check"
   * depois do último; numa unidade em construção, depois do último step que
   * existe não há step seguinte, e o modal diz que o resto está em preparação.
   * O modal abre 600 ms depois, para não se sobrepor à última mensagem.
   */
  const handleLessonComplete = useCallback(
    async (report: SummaryReport | null) => {
      if (lessonCompleted) return;
      setLessonCompleted(true);

      let nextStepId: string | null = null;

      if (unitId && activeStepId) {
        // Sem a lista da unidade (o pedido falhou), não se anuncia nada.
        nextStepId = unitSteps.length ? nextLessonStepId(unitSteps, activeStepId, unitUnderConstruction) : null;
        const progressRes = await authFetch(`/api/progress/?variant=${encodeURIComponent(variant)}`).catch(
          () => null,
        );

        const progressData = progressRes?.ok ? await progressRes.json().catch(() => null) : null;
        addCompletedSteps([activeStepId, ...unitCompletedStepIds(progressData?.completed_steps, unitId)]);
      }

      setTimeout(() => {
        setLessonCompleteReport(report);
        setLessonCompleteNextStepId(nextStepId);
        setLessonCompleteNextUnderConstruction(nextStepId === null && unitUnderConstruction);
        setShowLessonCompleteModal(true);
      }, 600);
    },
    [lessonCompleted, unitId, activeStepId, variant, unitSteps, unitUnderConstruction, addCompletedSteps, authFetch],
  );

  return {
    lessonCompleted,
    unitSteps,
    completedSteps,
    showLessonCompleteModal,
    lessonCompleteReport,
    lessonCompleteNextStepId,
    lessonCompleteNextUnderConstruction,
    handleLessonComplete,
  };
}
