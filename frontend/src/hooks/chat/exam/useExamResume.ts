/**
 * src/hooks/chat/exam/useExamResume.ts
 *
 * Arranque do exame ao abrir a rota e reposição do resultado depois de um
 * refresh.
 *
 * O resultado final fica guardado no sessionStorage até o candidato
 * carregar em "Return to Dashboard" no modal de resultado. Se a página for
 * recarregada nesse intervalo, o resultado é reposto e o exame não volta a
 * arrancar.
 */
import { useEffect, useRef, useState } from "react";
import { getExamResultPending } from "../assessment/assessmentSessionStorage";
import type { ExamFlowStep, ExamResultData } from "./examTypes";

/** Parâmetros de `useExamResume`. */
export interface ExamResumeParams {
  /** true na rota do exame de nível. */
  isExamMode: boolean;
  /** Nível CEFR do exame; chave do resultado pendente. */
  level: string;
  /** Step actual do fluxo. */
  examStep: ExamFlowStep;
  /** Função que arranca o exame. */
  startExam: () => Promise<void>;
  /** Repõe o resultado guardado, para o modal voltar a aparecer. */
  setExamResult: (result: ExamResultData) => void;
  /** Põe o exame no momento que corresponde ao resultado reposto. */
  setExamStep: (step: ExamFlowStep) => void;
}

/** Repõe o resultado pendente ou arranca o exame quando a rota abre. */
export function useExamResume({
  isExamMode,
  level,
  examStep,
  startExam,
  setExamResult,
  setExamStep,
}: ExamResumeParams): void {
  /** Versão mais recente de `startExam`, lida pelo temporizador de arranque. */
  const startExamRef = useRef(startExam);
  useEffect(() => {
    startExamRef.current = startExam;
  });

  // Reposição do resultado pendente, feita durante o render sempre que o
  // modo ou o nível mudam. Quando há resultado, o step passa a "submitted"
  // antes do efeito de arranque correr.
  /** Nível para o qual o resultado pendente deve ser procurado; null fora do modo. */
  const pendingResultKey = isExamMode ? level : null;
  /** Última chave já verificada; undefined antes da primeira verificação. */
  const [checkedPendingResultKey, setCheckedPendingResultKey] = useState<
    string | null | undefined
  >(undefined);
  if (checkedPendingResultKey !== pendingResultKey) {
    setCheckedPendingResultKey(pendingResultKey);
    if (pendingResultKey !== null && examStep === "idle") {
      const pending = getExamResultPending<ExamResultData>(level);
      if (pending) {
        setExamResult(pending);
        setExamStep("submitted");
      }
    }
  }

  // Arranque com um atraso de 500 ms. Em desenvolvimento, o StrictMode
  // monta, desmonta e volta a montar: a limpeza cancela o primeiro
  // temporizador e só o segundo chama startExam().
  useEffect(() => {
    if (!isExamMode) return;
    if (examStep !== "idle") return;
    const t = setTimeout(() => {
      void startExamRef.current();
    }, 500);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isExamMode, level]);
}
