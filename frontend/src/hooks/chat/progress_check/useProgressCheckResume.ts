/**
 * src/hooks/chat/progress_check/useProgressCheckResume.ts
 *
 * Arranque do Progress Check ao abrir a rota e reposição do resultado
 * depois de um refresh.
 *
 * O resultado final fica guardado no sessionStorage até o aluno carregar
 * em "Return to Dashboard" no modal de resultado. Se a página for recarregada nesse intervalo, o
 * resultado é reposto e o fluxo não volta a arrancar, o que criaria uma
 * sessão nova.
 */
import { useEffect, useRef, useState } from "react";
import { getProgressCheckResultPending } from "../assessment/assessmentSessionStorage";
import type { ProgressCheckFlowStep, ProgressCheckResult } from "./progressCheckTypes";

/** Parâmetros de `useProgressCheckResume`. */
export interface ProgressCheckResumeParams {
  /** true na rota do Progress Check. */
  isProgressCheckMode: boolean;
  /** Código da unidade; chave do resultado pendente. */
  unitCode: string;
  /** Step actual do fluxo. */
  step: ProgressCheckFlowStep;
  /** Função que arranca o fluxo. */
  start: () => Promise<void>;
  /** Repõe o resultado guardado, para o modal voltar a aparecer. */
  setResult: (result: ProgressCheckResult) => void;
  /** Põe o Progress Check no momento que corresponde ao resultado reposto. */
  setStep: (step: ProgressCheckFlowStep) => void;
}

/** Repõe o resultado pendente ou arranca o fluxo quando a rota abre. */
export function useProgressCheckResume({
  isProgressCheckMode,
  unitCode,
  step,
  start,
  setResult,
  setStep,
}: ProgressCheckResumeParams): void {
  /** Versão mais recente de `start`, lida pelo temporizador de arranque. */
  const startRef = useRef(start);
  useEffect(() => {
    startRef.current = start;
  });

  // Reposição do resultado pendente, feita durante o render sempre que o
  // modo ou a unidade mudam. Quando há resultado, o step passa a
  // "completed" antes do efeito de arranque correr.
  /** Unidade para a qual o resultado pendente deve ser procurado; null fora do modo. */
  const pendingResultKey = isProgressCheckMode ? unitCode : null;
  /** Última chave já verificada; undefined antes da primeira verificação. */
  const [checkedPendingResultKey, setCheckedPendingResultKey] = useState<
    string | null | undefined
  >(undefined);
  if (checkedPendingResultKey !== pendingResultKey) {
    setCheckedPendingResultKey(pendingResultKey);
    if (pendingResultKey !== null && step === "idle") {
      const pending = getProgressCheckResultPending<ProgressCheckResult>(unitCode);
      if (pending) {
        setResult(pending);
        setStep("completed");
      }
    }
  }

  // Arranque com um atraso de 300 ms. Em desenvolvimento, o StrictMode
  // monta, desmonta e volta a montar: a limpeza cancela o primeiro
  // temporizador e só o segundo chama start().
  useEffect(() => {
    if (!isProgressCheckMode) return;
    if (step !== "idle") return;
    const t = setTimeout(() => {
      void startRef.current();
    }, 300);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isProgressCheckMode, unitCode]);
}
