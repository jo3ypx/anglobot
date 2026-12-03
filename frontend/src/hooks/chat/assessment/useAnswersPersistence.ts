/**
 * src/hooks/chat/assessment/useAnswersPersistence.ts
 *
 * Grava no servidor as respostas de um módulo de avaliação em curso:
 * a pedido (ao avançar de exercício) e ao fechar ou recarregar a página.
 *
 * O envio ao fechar a página usa `fetch` com `keepalive`, através do
 * `authFetch`: o pedido continua depois de a página descarregar e leva o
 * cabeçalho Authorization e o prefixo VITE_API_BASE_URL, que o backend
 * (autenticação JWT por cabeçalho) exige.
 */
import { useCallback, useEffect } from "react";
import type { AuthFetch } from "../../auth/useAuthFetch";

/** Parâmetros de `useAnswersPersistence`. */
export interface AnswersPersistenceParams {
  /** Endpoint que recebe as respostas (aceita PATCH e POST). */
  endpoint: string;
  /** Sessão de avaliação; sem sessão nada é gravado. */
  sessionId: number | null;
  /** Respostas do módulo actual, por chave de pergunta. */
  answers: Record<string, string>;
  /** Módulo actual. */
  currentModule: string | null;
  /** Índice do exercício visível, enviado ao fechar a página. */
  currentExerciseIndex: number;
  /** true enquanto o aluno está no ecrã de exercícios. */
  isAnswering: boolean;
  /** Função `authFetch` para os pedidos autenticados. */
  authFetch: AuthFetch;
}

/**
 * Liga a gravação de respostas de um fluxo de avaliação.
 *
 * @returns `saveAnswers(exerciseIndex)`, que envia as respostas actuais
 *   com PATCH e ignora falhas, para não interromper o aluno.
 */
export function useAnswersPersistence({
  endpoint,
  sessionId,
  answers,
  currentModule,
  currentExerciseIndex,
  isAnswering,
  authFetch,
}: AnswersPersistenceParams): (exerciseIndex: number) => Promise<void> {
  const saveAnswers = useCallback(
    async (exerciseIndex: number) => {
      if (!sessionId) return;
      try {
        await authFetch(endpoint, {
          method: "PATCH",
          json: {
            session_id: sessionId,
            answers,
            current_exercise: exerciseIndex,
            current_module: currentModule,
          },
        });
      } catch {
        // A falha é ignorada: as respostas voltam a ser enviadas no
        // exercício seguinte e na pontuação do módulo.
      }
    },
    [sessionId, answers, currentModule, endpoint, authFetch],
  );

  // Enquanto o aluno responde, envia as respostas se a página for fechada
  // ou recarregada. O endpoint aceita POST para este caso.
  useEffect(() => {
    if (!sessionId || !isAnswering) return;

    const handleBeforeUnload = () => {
      authFetch(endpoint, {
        method: "POST",
        keepalive: true,
        json: {
          session_id: sessionId,
          answers,
          current_exercise: currentExerciseIndex,
          current_module: currentModule,
        },
      }).catch(() => {
        // A página está a descarregar; não há como tratar a falha.
      });
    };

    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => window.removeEventListener("beforeunload", handleBeforeUnload);
  }, [sessionId, answers, currentExerciseIndex, currentModule, isAnswering, endpoint, authFetch]);

  return saveAnswers;
}
