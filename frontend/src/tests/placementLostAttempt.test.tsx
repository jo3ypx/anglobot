/**
 * src/tests/placementLostAttempt.test.tsx
 *
 * O que o teste de nivelamento mostra como resultado, e quando não mostra nada.
 *
 * O nível só chega no fim: nem o arranque nem uma resposta a meio o trazem,
 * porque num teste adaptativo vê-lo subir é a confirmação de que a resposta
 * anterior foi acertada (services/placement/placement_engine.py). Por isso o
 * `estimatedLevel` do estado vale `null` durante toda a prova.
 *
 * Daí decorre o resto: uma tentativa que o servidor não chegue a fechar — sem
 * rede, pedido recusado, ou sessão já expirada — **não tem resultado nenhum**,
 * porque o PlacementAttempt só é criado no fecho. Nesses casos a tentativa
 * perde-se e recomeça-se do princípio, em vez de ser mostrado um nível que o
 * servidor não apurou.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { renderHook, act, waitFor } from "@testing-library/react";

/** O que o `POST /api/placement/start/` devolve: sessão, pergunta e θ, sem nível. */
const ARRANQUE = {
  session_id: "s-1",
  question: {
    id: 11,
    question: "I ___ to school every day.",
    question_type: "multiple_choice",
    options: { A: "go", B: "goes", C: "going", D: "gone" },
  },
  question_number: 1,
  theta: 0,
};

/** Resposta intermédia: a pergunta seguinte e as contagens, e mais nada. */
const A_MEIO = {
  completed: false,
  next_question: {
    id: 12,
    question: "She ___ coffee.",
    question_type: "multiple_choice",
    options: { A: "drink", B: "drinks", C: "drank", D: "drunk" },
  },
  question_number: 2,
  total_questions: 1,
};

/** Resposta final: é aqui que o nível aparece pela primeira vez. */
const NO_FIM = {
  completed: true,
  estimated_level: "B2",
  theta: 1.2,
  sem: 0.7,
  ci_low: "B1",
  ci_high: "C1",
  total_questions: 12,
  correct_count: 9,
  log: [],
};

function resposta(corpo: unknown, status = 200) {
  return new Response(JSON.stringify(corpo), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

/** O hook com a sessão aberta e uma resposta dada, que é o estado de partida. */
async function comUmaRespostaDada() {
  const { usePlacement } = await import("../hooks/onboarding/usePlacement");
  const { result } = renderHook(() => usePlacement());

  await act(async () => {
    await result.current.startPlacement();
  });
  await act(async () => {
    await result.current.submitAnswer("A");
  });
  return result;
}

describe("o nível do teste de nivelamento só chega no fim", () => {
  beforeEach(() => {
    vi.spyOn(globalThis, "fetch").mockImplementation((entrada) => {
      const url = String(entrada);
      if (url.includes("/api/placement/start/"))
        return Promise.resolve(resposta(ARRANQUE));
      if (url.includes("/api/placement/answer/"))
        return Promise.resolve(resposta(A_MEIO));
      return Promise.reject(new Error("pedido não previsto: " + url));
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("o arranque abre a sessão sem nível nenhum", async () => {
    const { usePlacement } = await import("../hooks/onboarding/usePlacement");
    const { result } = renderHook(() => usePlacement());

    await act(async () => {
      await result.current.startPlacement();
    });

    expect(result.current.sessionId).toBe("s-1");
    expect(result.current.currentQuestion?.id).toBe(11);
    expect(result.current.estimatedLevel).toBeNull();
  });

  it("uma resposta a meio traz a pergunta seguinte e continua sem nível", async () => {
    const result = await comUmaRespostaDada();

    expect(result.current.completed).toBe(false);
    expect(result.current.currentQuestion?.id).toBe(12);
    expect(result.current.estimatedLevel).toBeNull();
  });

  it("a resposta final é a primeira que traz o nível", async () => {
    const result = await comUmaRespostaDada();

    vi.mocked(globalThis.fetch).mockResolvedValueOnce(resposta(NO_FIM));
    await act(async () => {
      await result.current.submitAnswer("B");
    });

    expect(result.current.completed).toBe(true);
    expect(result.current.estimatedLevel).toBe("B2");
    expect(result.current.endedWithoutResult).toBe(false);
  });
});

describe("a tentativa que o servidor não fecha perde-se", () => {
  beforeEach(() => {
    vi.spyOn(globalThis, "fetch").mockImplementation((entrada) => {
      const url = String(entrada);
      if (url.includes("/api/placement/start/"))
        return Promise.resolve(resposta(ARRANQUE));
      if (url.includes("/api/placement/answer/"))
        return Promise.resolve(resposta(A_MEIO));
      return Promise.reject(new Error("pedido não previsto: " + url));
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("sem rede não mostra nível, e diz que houve respostas", async () => {
    const result = await comUmaRespostaDada();

    // O /api/placement/time-up/ cai no ramo que rejeita.
    // `act` assíncrono: o forceComplete lança o pedido e não o espera, e é
    // dentro dele que o estado volta a mudar.
    await act(async () => {
      result.current.forceComplete();
    });

    await waitFor(() => expect(result.current.endedWithoutResult).toBe(true));
    expect(result.current.completed).toBe(true);
    expect(result.current.estimatedLevel).toBeNull();
    expect(result.current.endedWithoutAnswers).toBe(false);
  });

  it("com o pedido recusado pelo servidor, a saída é a mesma", async () => {
    const result = await comUmaRespostaDada();

    vi.mocked(globalThis.fetch).mockResolvedValueOnce(
      resposta({ detail: "nope" }, 500),
    );
    // `act` assíncrono: o forceComplete lança o pedido e não o espera, e é
    // dentro dele que o estado volta a mudar.
    await act(async () => {
      result.current.forceComplete();
    });

    await waitFor(() => expect(result.current.endedWithoutResult).toBe(true));
    expect(result.current.estimatedLevel).toBeNull();
  });

  it("com `recorded: false`, a sessão já tinha fechado e não há nível", async () => {
    const result = await comUmaRespostaDada();

    vi.mocked(globalThis.fetch).mockResolvedValueOnce(
      resposta({ completed: true, recorded: false }),
    );
    // `act` assíncrono: o forceComplete lança o pedido e não o espera, e é
    // dentro dele que o estado volta a mudar.
    await act(async () => {
      result.current.forceComplete();
    });

    await waitFor(() => expect(result.current.endedWithoutResult).toBe(true));
    expect(result.current.estimatedLevel).toBeNull();
    expect(result.current.endedWithoutAnswers).toBe(false);
  });

  it("sem uma única resposta, a marca distingue o texto do aviso", async () => {
    const { usePlacement } = await import("../hooks/onboarding/usePlacement");
    const { result } = renderHook(() => usePlacement());
    await act(async () => {
      await result.current.startPlacement();
    });

    // `act` assíncrono: o forceComplete lança o pedido e não o espera, e é
    // dentro dele que o estado volta a mudar.
    await act(async () => {
      result.current.forceComplete();
    });

    await waitFor(() => expect(result.current.endedWithoutResult).toBe(true));
    expect(result.current.endedWithoutAnswers).toBe(true);
    expect(result.current.estimatedLevel).toBeNull();
  });

  it("fechando o servidor a tentativa, é esse o nível que fica", async () => {
    const result = await comUmaRespostaDada();

    vi.mocked(globalThis.fetch).mockResolvedValueOnce(
      resposta({ ...NO_FIM, recorded: true }),
    );
    // `act` assíncrono: o forceComplete lança o pedido e não o espera, e é
    // dentro dele que o estado volta a mudar.
    await act(async () => {
      result.current.forceComplete();
    });

    await waitFor(() => expect(result.current.estimatedLevel).toBe("B2"));
    expect(result.current.completed).toBe(true);
    expect(result.current.endedWithoutResult).toBe(false);
    expect(result.current.totalQuestions).toBe(12);
  });
});
