/**
 * src/tests/progressCheckMessages.test.ts
 *
 * Fixa o comportamento das funções puras de
 * hooks/chat/progress_check/progressCheckMessages.ts e
 * hooks/chat/assessment/assessmentUtils.ts: módulo seguinte, nome da
 * unidade nas mensagens, prompt das regras do módulo e repetição de
 * pedidos.
 */
import { describe, it, expect } from "vitest";
import {
  getNextModulePC,
  buildProgressCheckMessageContext,
  buildModuleRulesPromptPC,
} from "../hooks/chat/progress_check/progressCheckMessages";
import { fetchWithRetry, getModuleLabel } from "../hooks/chat/assessment/assessmentUtils";

/** A ordem dos módulos do Progress Check. */
const ORDER = ["listening", "reading_use_of_english", "writing", "speaking"];

describe("getNextModulePC", () => {
  it("devolve o módulo seguinte", () => {
    expect(getNextModulePC("listening", ORDER)).toBe("reading_use_of_english");
  });
  it("devolve null no último módulo", () => {
    expect(getNextModulePC("speaking", ORDER)).toBe(null);
  });
  it("devolve null para um módulo fora da ordem", () => {
    expect(getNextModulePC("grammar", ORDER)).toBe(null);
  });
});

describe("buildProgressCheckMessageContext", () => {
  it("retira o sufixo '— Progress Check' e antepõe o número da unidade", () => {
    const { unitPhrase, lessonContext } = buildProgressCheckMessageContext(
      "All about me — Progress Check",
      1,
      "listening",
      "A1",
      "UK",
    );
    expect(unitPhrase).toBe("Unit 1 — All about me");
    expect(lessonContext.unitTitle).toBe("Unit 1 — All about me Progress Check — Listening");
    expect(lessonContext.topic).toBe("Progress Check");
  });
  it("usa só o número quando não há título", () => {
    const { unitPhrase } = buildProgressCheckMessageContext(undefined, 3, "writing", "B1", "US");
    expect(unitPhrase).toBe("Unit 3");
  });
  it("usa só o título quando não há número", () => {
    const { unitPhrase } = buildProgressCheckMessageContext("Travel — Progress Check", null, "writing", "B1", "US");
    expect(unitPhrase).toBe("Travel");
  });
  it("sem título nem número, o título do contexto fica genérico", () => {
    const { unitPhrase, lessonContext } = buildProgressCheckMessageContext(undefined, null, "speaking", "C1", "UK");
    expect(unitPhrase).toBe("");
    expect(lessonContext.unitTitle).toBe("Progress Check — Speaking");
  });
});

describe("buildModuleRulesPromptPC", () => {
  it("inclui a duração, o número de exercícios e os factos do módulo", () => {
    const prompt = buildModuleRulesPromptPC("OPEN", "listening", 8, 4, false);
    expect(prompt).toContain("duration = 8 minutes, number of exercises = 4");
    expect(prompt).toContain("audio play limits can vary by exercise");
    expect(prompt).toContain("Listening module");
  });
  it("só no último módulo pede para não mencionar módulos seguintes", () => {
    const last = buildModuleRulesPromptPC("OPEN", "speaking", 8, 2, true);
    const notLast = buildModuleRulesPromptPC("OPEN", "writing", 10, 2, false);
    expect(last).toContain("This is the last module");
    expect(notLast.includes("This is the last module")).toBe(false);
  });
});

describe("getModuleLabel", () => {
  it("devolve o nome legível ou o próprio identificador", () => {
    expect(getModuleLabel("reading_use_of_english")).toBe("Reading & Use of English");
    expect(getModuleLabel("outro")).toBe("outro");
  });
});

describe("fetchWithRetry", () => {
  it("não repete respostas 4xx", async () => {
    let calls = 0;
    const res = await fetchWithRetry(async () => {
      calls++;
      return new Response(null, { status: 429 });
    }, 3, 1);
    expect(res.status).toBe(429);
    expect(calls).toBe(1);
  });
  it("repete 5xx e devolve a primeira resposta abaixo de 500", async () => {
    let calls = 0;
    const res = await fetchWithRetry(async () => {
      calls++;
      return new Response(null, { status: calls < 3 ? 503 : 200 });
    }, 3, 1);
    expect(res.status).toBe(200);
    expect(calls).toBe(3);
  });
  it("lança o último erro depois de maxRetries repetições", async () => {
    let calls = 0;
    let error: unknown = null;
    try {
      await fetchWithRetry(async () => {
        calls++;
        throw new Error("rede");
      }, 2, 1);
    } catch (err) {
      error = err;
    }
    expect((error as Error).message).toBe("rede");
    expect(calls).toBe(3);
  });
});
