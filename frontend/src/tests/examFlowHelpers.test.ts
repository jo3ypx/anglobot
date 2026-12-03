/**
 * src/tests/examFlowHelpers.test.ts
 *
 * Fixa o comportamento das funções de hooks/chat/exam/examMessages.ts e
 * hooks/chat/exam/examRequests.ts: módulo seguinte, contexto de lição,
 * prompt das regras do módulo, envio da pontuação e conclusão do exame.
 */
import { describe, it, expect } from "vitest";
import {
  getNextModule,
  buildExamLessonContext,
  buildModuleRulesPrompt,
} from "../hooks/chat/exam/examMessages";
import { scoreExamModule, completeExam } from "../hooks/chat/exam/examRequests";

/** Resposta JSON com o estado indicado. */
const jsonResponse = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

/** Cria um authFetch falso que regista os pedidos e devolve `response`. */
function fakeAuthFetch(response: () => Response) {
  const calls: { path: string; options: { json?: Record<string, unknown> } }[] = [];
  const authFetch = async (path: string, options: { json?: Record<string, unknown> } = {}) => {
    calls.push({ path, options });
    return response();
  };
  return { authFetch, calls };
}

describe("getNextModule", () => {
  it("segue a ordem do exame", () => {
    expect(getNextModule("listening")).toBe("reading_use_of_english");
    expect(getNextModule("reading_use_of_english")).toBe("writing");
    expect(getNextModule("writing")).toBe("speaking");
  });
  it("devolve null no último módulo e fora da ordem", () => {
    expect(getNextModule("speaking")).toBe(null);
    expect(getNextModule("grammar")).toBe(null);
  });
});

describe("buildExamLessonContext", () => {
  it("usa o nível e o nome do módulo no título", () => {
    const ctx = buildExamLessonContext("B2", "UK", "reading_use_of_english", {
      module: "reading_use_of_english",
      level: "B2",
      variant: "UK",
    });
    expect(ctx.unitTitle).toBe("B2 Level Exam — Reading & Use of English");
    expect(ctx.topic).toBe("Level Exam");
    expect(ctx.examContext?.module).toBe("reading_use_of_english");
  });
});

describe("buildModuleRulesPrompt", () => {
  it("inclui nível, duração, número de exercícios e factos do módulo", () => {
    const prompt = buildModuleRulesPrompt("OPEN", "C1", "speaking", 15, 4, true);
    expect(prompt).toContain("rules for the C1 Speaking module");
    expect(prompt).toContain("duration = 15 minutes, number of exercises = 4");
    expect(prompt).toContain("each exercise has its own time limit");
    expect(prompt).toContain("This is the last module of the exam");
  });
});

describe("scoreExamModule", () => {
  it("envia o Speaking para /api/exam/speaking/ com a transcrição por ordem de chave", async () => {
    const { authFetch, calls } = fakeAuthFetch(() => jsonResponse(200, { score: 72 }));
    const score = await scoreExamModule(authFetch as never, 5, "speaking", {
      "2-1": "second",
      "1-10": "tenth",
      "1-2": "first-two",
      "1-3": "",
    });
    expect(score).toBe(72);
    expect(calls[0].path).toBe("/api/exam/speaking/");
    expect(calls[0].options.json?.transcript).toBe("first-two\n\ntenth\n\nsecond");
  });
  it("no Speaking, devolve 0 quando o servidor não envia um número", async () => {
    const { authFetch } = fakeAuthFetch(() => jsonResponse(200, {}));
    expect(await scoreExamModule(authFetch as never, 5, "speaking", {})).toBe(0);
  });
  it("envia os outros módulos para /api/exam/score-module/", async () => {
    const { authFetch, calls } = fakeAuthFetch(() => jsonResponse(200, { score: 80, correct: 8, total: 10 }));
    const score = await scoreExamModule(authFetch as never, 5, "listening", { "1-1": "A" });
    expect(score).toBe(80);
    expect(calls[0].path).toBe("/api/exam/score-module/");
    expect(calls[0].options.json?.module).toBe("listening");
  });
  it("lança erro com a mensagem do servidor numa resposta 4xx", async () => {
    const { authFetch } = fakeAuthFetch(() => jsonResponse(400, { message: "bad" }));
    let error: unknown = null;
    try {
      await scoreExamModule(authFetch as never, 5, "writing", {});
    } catch (err) {
      error = err;
    }
    expect((error as Error).message).toBe("bad");
  });
});

describe("completeExam", () => {
  it("devolve o corpo da resposta", async () => {
    const { authFetch } = fakeAuthFetch(() => jsonResponse(200, { passed: true, percentage: 81 }));
    const data = await completeExam(authFetch as never, 9);
    expect(data.passed).toBe(true);
    expect(data.percentage).toBe(81);
  });
  it("lança erro quando o backend recusa a conclusão", async () => {
    const { authFetch } = fakeAuthFetch(() =>
      jsonResponse(400, { message: "Cannot complete exam before every component of the level has been scored" }),
    );
    let error: unknown = null;
    try {
      await completeExam(authFetch as never, 9);
    } catch (err) {
      error = err;
    }
    expect((error as Error).message).toBe("Cannot complete exam before every component of the level has been scored");
  });
});
