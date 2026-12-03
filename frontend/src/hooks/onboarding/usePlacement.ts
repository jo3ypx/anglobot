/**
 * src/hooks/onboarding/usePlacement.ts
 *
 * Estado e pedidos do teste de nivelamento (placement) adaptativo. O
 * backend escolhe cada pergunta a partir das respostas anteriores e faz lá
 * todo o cálculo; o nível, o theta e o erro padrão só voltam na resposta
 * final. Os pedidos são anónimos: o placement é feito antes de existir
 * conta de utilizador.
 */
import { API_BASE_URL } from "../../lib/api";
import { useCallback, useState } from "react";
import type {
  CEFRLevel,
  PlacementQuestion,
  PlacementStartResponse,
  PlacementAnswerResponse,
  PlacementLogEntry,
  PlacementTimeUpResponse,
} from "../../types";

/* ─── STATE ────────────────────────────────────────────────────────────────── */

/** Estado do teste de nivelamento, actualizado a partir das respostas da API. */
export interface PlacementState {
  /** Sessão anónima criada por /api/placement/start/. */
  sessionId: string | null;
  /** Pergunta a responder; null antes de começar e depois de concluído. */
  currentQuestion: PlacementQuestion | null;
  /** Número da pergunta actual (a partir de 1). */
  questionNumber: number;
  /** Capacidade estimada (theta, modelo IRT). */
  theta: number;
  /** Erro padrão da estimativa de theta. */
  sem: number | null;
  /**
   * Nível CEFR apurado no fim. Fica a `null` enquanto o teste decorre: o
   * servidor só o envia no resultado, e uma tentativa que não chegue lá não
   * tem nível nenhum para mostrar.
   */
  estimatedLevel: CEFRLevel | null;
  /** true quando o backend terminou o teste ou o tempo esgotou. */
  completed: boolean;
  /**
   * true quando o teste fechou sem resultado: ou o tempo esgotou-se sem uma
   * única resposta, ou o servidor não chegou a fechar a tentativa — sem rede,
   * ou com a sessão já expirada. Nos dois casos a tentativa perde-se e
   * recomeça-se do princípio; o `endedWithoutAnswers` distingue os textos.
   */
  endedWithoutResult: boolean;
  /**
   * true quando o teste fechou sem uma única resposta dada. Só serve para
   * escolher o texto do aviso: as duas saídas são a mesma.
   */
  endedWithoutAnswers: boolean;
  /** Respostas certas. */
  correctCount: number;
  /** Perguntas respondidas. */
  totalQuestions: number;
  /** Limite inferior do intervalo de confiança do nível. */
  ciLow: CEFRLevel | null;
  /** Limite superior do intervalo de confiança do nível. */
  ciHigh: CEFRLevel | null;
  /** Registo das perguntas respondidas devolvido pelo backend. */
  log: PlacementLogEntry[];
  /** true enquanto há um pedido em curso. */
  loading: boolean;
  /** Mensagem do último pedido falhado. */
  error: string | null;
}

/** Estado antes de começar o teste. */
const initialState: PlacementState = {
  sessionId: null,
  currentQuestion: null,
  questionNumber: 0,
  theta: 0,
  sem: null,
  estimatedLevel: null,
  completed: false,
  endedWithoutResult: false,
  endedWithoutAnswers: false,
  correctCount: 0,
  totalQuestions: 0,
  ciLow: null,
  ciHigh: null,
  log: [],
  loading: false,
  error: null,
};

/* ─── HELPERS ──────────────────────────────────────────────────────────────── */

/**
 * Obtém a mensagem de erro de uma resposta falhada.
 *
 * @returns O campo `message` do corpo JSON, ou uma mensagem com o estado HTTP.
 */
async function parseApiError(response: Response): Promise<string> {
  try {
    const data = await response.json();
    return data?.message ?? `Request failed with status ${response.status}`;
  } catch {
    return `Request failed with status ${response.status}`;
  }
}

/* ─── HOOK ─────────────────────────────────────────────────────────────────── */

/** Estado e acções devolvidos por `usePlacement`. */
export interface Placement extends PlacementState {
  /**
   * Cria a sessão e carrega a primeira pergunta.
   *
   * @throws O erro do pedido, depois de o guardar em `error`.
   */
  startPlacement: () => Promise<PlacementStartResponse>;
  /**
   * Envia a resposta à pergunta actual e carrega a seguinte ou o resultado.
   *
   * @param answer Resposta já normalizada.
   * @throws Quando não há sessão ou pergunta activa, ou o erro do pedido.
   */
  submitAnswer: (answer: string) => Promise<PlacementAnswerResponse>;
  /** Volta ao estado inicial, para uma tentativa nova sem recarregar a página. */
  resetPlacement: () => void;
  /**
   * Termina o teste porque o tempo acabou. Avisa o servidor
   * (/api/placement/time-up/), que fecha a sessão, classifica-a pela mesma
   * regra de um teste que acaba sozinho e grava o PlacementAttempt. Sem rede,
   * ou com a sessão já fechada, não há tentativa nenhuma — ela só passa a
   * existir no fecho —, e o ecrã diz que se perdeu em vez de mostrar um nível.
   */
  forceComplete: () => void;
}

/** Cria o estado e as acções do teste de nivelamento. */
export function usePlacement(): Placement {
  const [state, setState] = useState<PlacementState>(initialState);

  const startPlacement =
    useCallback(async (): Promise<PlacementStartResponse> => {
      setState((prev) => ({ ...prev, loading: true, error: null }));

      try {
        const response = await fetch(`${API_BASE_URL}/api/placement/start/`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
        });

        if (!response.ok) {
          throw new Error(await parseApiError(response));
        }

        const data = (await response.json()) as PlacementStartResponse;

        setState({
          ...initialState,
          sessionId: data.session_id,
          currentQuestion: data.question,
          questionNumber: data.question_number,
          theta: data.theta,
          sem: data.sem ?? null,
          loading: false,
        });

        return data;
      } catch (error) {
        const message =
          error instanceof Error ? error.message : "Could not start placement.";
        setState((prev) => ({ ...prev, loading: false, error: message }));
        throw error;
      }
    }, []);

  const submitAnswer = useCallback(
    async (answer: string): Promise<PlacementAnswerResponse> => {
      if (!state.sessionId || !state.currentQuestion) {
        throw new Error("No active placement session.");
      }

      setState((prev) => ({ ...prev, loading: true, error: null }));

      try {
        const response = await fetch(`${API_BASE_URL}/api/placement/answer/`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            session_id: state.sessionId,
            question_id: state.currentQuestion.id,
            answer,
          }),
        });

        if (!response.ok) {
          throw new Error(await parseApiError(response));
        }

        const data = (await response.json()) as PlacementAnswerResponse;

        // Se o tempo esgotou enquanto o pedido estava em curso
        // (forceComplete), o teste continua concluído e não é mostrada
        // outra pergunta.
        setState((prev) => {
          const completed = prev.completed || data.completed;
          return {
            ...prev,
            currentQuestion: completed ? null : (data.next_question ?? null),
            questionNumber: data.question_number ?? prev.questionNumber,
            theta: data.theta ?? prev.theta,
            sem: data.sem ?? prev.sem,
            estimatedLevel: data.estimated_level ?? prev.estimatedLevel,
            completed,
            correctCount: data.correct_count ?? prev.correctCount,
            totalQuestions: data.total_questions ?? prev.totalQuestions + 1,
            ciLow: data.ci_low ?? prev.ciLow,
            ciHigh: data.ci_high ?? prev.ciHigh,
            log: data.log ?? prev.log,
            loading: false,
          };
        });

        return data;
      } catch (error) {
        const message =
          error instanceof Error ? error.message : "Could not submit answer.";
        setState((prev) => ({ ...prev, loading: false, error: message }));
        throw error;
      }
    },
    [state.sessionId, state.currentQuestion],
  );

  // Além de marcar o teste como concluído no ecrã, avisa o servidor, que é
  // onde o PlacementAttempt é criado. A conclusão local nunca depende do
  // pedido — o candidato vê o resultado mesmo sem rede.
  const forceComplete = useCallback(() => {
    const sessionId = state.sessionId;
    setState((prev) => ({ ...prev, completed: true, currentQuestion: null }));
    if (!sessionId) return;
    void (async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/api/placement/time-up/`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ session_id: sessionId }),
        });
        if (!response.ok) {
          // O servidor recusou fechar a tentativa: mesma saída da falha de
          // rede, porque o resultado não existe de qualquer maneira.
          setState((prev) => ({
            ...prev,
            endedWithoutResult: true,
            endedWithoutAnswers: prev.totalQuestions === 0,
            estimatedLevel: null,
          }));
          return;
        }
        const data = (await response.json()) as PlacementTimeUpResponse;
        if (!data.recorded) {
          // O servidor não fechou a tentativa: a sessão já tinha expirado ou
          // já estava fechada. Não há resultado, e não há estimativa local que
          // valha — o nível só vem no fecho. A tentativa perde-se e recomeça-se
          // do princípio.
          setState((prev) => ({
            ...prev,
            endedWithoutResult: true,
            endedWithoutAnswers: prev.totalQuestions === 0,
            estimatedLevel: null,
          }));
          return;
        }
        // O servidor classificou a tentativa com a regra do fim normal
        // (final_level_from_evidence): é esse o nível que fica registado, e é
        // esse que o ecrã passa a mostrar.
        setState((prev) => ({
          ...prev,
          theta: data.theta ?? prev.theta,
          sem: data.sem ?? prev.sem,
          estimatedLevel: data.estimated_level ?? prev.estimatedLevel,
          ciLow: data.ci_low ?? prev.ciLow,
          ciHigh: data.ci_high ?? prev.ciHigh,
          totalQuestions: data.total_questions ?? prev.totalQuestions,
          correctCount: data.correct_count ?? prev.correctCount,
          log: data.log ?? prev.log,
        }));
      } catch {
        // Sem rede o servidor não fecha a tentativa, e por isso ela não existe:
        // o PlacementAttempt só é criado no fecho. Mesma saída da recusa acima.
        setState((prev) => ({
          ...prev,
          endedWithoutResult: true,
          endedWithoutAnswers: prev.totalQuestions === 0,
          estimatedLevel: null,
        }));
      }
    })();
  }, [state.sessionId]);

  const resetPlacement = useCallback(() => setState(initialState), []);

  return {
    ...state,
    startPlacement,
    submitAnswer,
    resetPlacement,
    forceComplete,
  };
}
