/**
 * src/hooks/chat/exam/examRequests.ts
 *
 * Pedidos ao backend no fim de cada módulo do exame: pontuação do módulo e
 * conclusão do exame. Repetem-se automaticamente em falhas de rede e 5xx
 * (`fetchWithRetry`).
 */
import type { useAuthFetch } from "../../auth/useAuthFetch";
import { fetchWithRetry } from "../assessment/assessmentUtils";

/** Função de pedido autenticado devolvida por `useAuthFetch`. */
type AuthFetch = ReturnType<typeof useAuthFetch>;

/**
 * Envia as respostas de um módulo para pontuação.
 *
 * O Speaking vai para POST /api/exam/speaking/, com as respostas e uma
 * transcrição única (as respostas por ordem de chave, separadas por linha
 * em branco); a avaliação é feita no servidor. Os restantes módulos vão
 * para POST /api/exam/score-module/.
 *
 * @param authFetch Função de pedido autenticado.
 * @param sessionId Sessão do exame.
 * @param module Módulo a pontuar.
 * @param answers Respostas do módulo, por chave "{exercise_number}-{pergunta}".
 * @returns A pontuação do módulo (0–100); no Speaking, 0 se o servidor não
 *   devolver um número.
 * @throws Quando o pedido falha ou o servidor responde com erro.
 */
export async function scoreExamModule(
  authFetch: AuthFetch,
  sessionId: number | null,
  module: string,
  answers: Record<string, string>,
): Promise<number> {
  let moduleScore: number;

  if (module === "speaking") {
    const transcript = Object.entries(answers)
      .sort(([a], [b]) => a.localeCompare(b, undefined, { numeric: true }))
      .map(([, val]) => val)
      .filter(Boolean)
      .join("\n\n");

    const res = await fetchWithRetry(() =>
      authFetch("/api/exam/speaking/", {
        method: "POST",
        json: {
          session_id: sessionId,
          transcript,
          answers,
        },
      }),
    );
    const data = await res.json();
    if (!res.ok) throw new Error(data.message ?? "Failed to submit speaking");
    moduleScore = typeof data.score === "number" ? data.score : 0;
  } else {
    const res = await fetchWithRetry(() =>
      authFetch("/api/exam/score-module/", {
        method: "POST",
        json: {
          session_id: sessionId,
          module,
          answers,
        },
      }),
    );

    const data = await res.json();

    if (!res.ok) throw new Error(data.message ?? "Failed to score module");

    moduleScore = data.score as number;
    console.info(
      `[Exam] Module "${module}" scored: ${data.correct ?? "—"}/${data.total ?? "—"} (${moduleScore}%)`,
    );
  }

  return moduleScore;
}

/** Resposta de POST /api/exam/complete/ usada pelo frontend. */
export interface ExamCompleteResponse {
  /** true quando foi certificado um nível, o tentado ou um anterior. */
  passed: boolean;
  /** Média dos cinco componentes do exame. */
  percentage: number;
  /** Nível desbloqueado no roadmap; null quando nenhum foi desbloqueado. */
  next_level?: string | null;
  /** A percentagem convertida para a escala Cambridge, ancorada no nível tentado. */
  cambridge_scale_score?: number;
  /** O nível certificado; null quando a nota fica abaixo de qualquer nível. */
  certified_level?: string | null;
  /** true quando foi certificado o nível tentado, e não um anterior; só assim o currículo avança. */
  reached_target_level?: boolean;
  /** true quando há feedback por componente para mostrar no modal de resultado. */
  feedback_available?: boolean;
}

/**
 * Conclui o exame (POST /api/exam/complete/). O backend só aceita depois de
 * pontuados todos os componentes do nível.
 *
 * @param authFetch Função de pedido autenticado.
 * @param sessionId Sessão do exame.
 * @returns O corpo da resposta.
 * @throws Quando o pedido falha ou o servidor responde com erro.
 */
export async function completeExam(
  authFetch: AuthFetch,
  sessionId: number | null,
): Promise<ExamCompleteResponse> {
  const completeRes = await fetchWithRetry(() =>
    authFetch("/api/exam/complete/", {
      method: "POST",
      json: { session_id: sessionId },
    }),
  );
  const completeData = await completeRes.json();
  if (!completeRes.ok) {
    throw new Error(completeData.message ?? "Failed to complete exam");
  }
  return completeData;
}
