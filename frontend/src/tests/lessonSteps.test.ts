/**
 * src/tests/lessonSteps.test.ts
 *
 * Fixa o comportamento das funções puras de hooks/chat/lesson/lessonSteps.ts:
 * ordem dos steps e progresso da unidade (steps da unidade, steps concluídos,
 * estado de cada step e step seguinte, também numa unidade em construção).
 */
import { describe, it, expect } from "vitest";
import {
  LESSON_STEPS,
  unitStepIds,
  unitCompletedStepIds,
  lessonStepStates,
  nextLessonStepId,
} from "../hooks/chat/lesson/lessonSteps";
describe("LESSON_STEPS", () => {
  it("segue a ordem pedagógica, de lesson_intro a writing", () => {
    expect(LESSON_STEPS).toEqual([
      "lesson_intro",
      "vocabulary",
      "grammar_in_context",
      "reading",
      "listening",
      "speaking",
      "writing",
    ]);
  });
});

describe("unitStepIds", () => {
  it("usa a lista do servidor, só com steps conhecidos e sem repetidos", () => {
    expect(unitStepIds(["lesson_intro", "reading", "reading", "roleplay", 3, "speaking"])).toEqual([
      "lesson_intro",
      "reading",
      "speaking",
    ]);
  });

  it("sem lista válida a unidade não tem steps, e não há lista por omissão", () => {
    expect(unitStepIds(undefined)).toEqual([]);
    expect(unitStepIds([])).toEqual([]);
    expect(unitStepIds(["roleplay"])).toEqual([]);
  });
});

describe("unitCompletedStepIds", () => {
  it("lê só os steps da unidade no formato <unidade>:<step>", () => {
    const server = ["A1_U1:lesson_intro", "B1_U1:lesson_intro", "B1_U1:vocabulary", "vocabulary", "B1_U1:", "B1_U1:vocabulary", 7];
    expect(unitCompletedStepIds(server, "B1_U1")).toEqual(["lesson_intro", "vocabulary"]);
  });

  it("sem lista ou sem unidade não há steps concluídos", () => {
    expect(unitCompletedStepIds(null, "B1_U1")).toEqual([]);
    expect(unitCompletedStepIds(["B1_U1:reading"], "")).toEqual([]);
  });
});

describe("lessonStepStates", () => {
  const steps = ["lesson_intro", "vocabulary", "grammar_in_context", "reading", "listening"];

  it("marca os anteriores concluídos, o actual e bloqueia os seguintes", () => {
    const states = lessonStepStates(steps, ["lesson_intro", "vocabulary", "grammar_in_context"], "reading");
    expect(states.map((s) => [s.id, s.completed, s.current, s.locked])).toEqual([
      ["lesson_intro", true, false, false],
      ["vocabulary", true, false, false],
      ["grammar_in_context", true, false, false],
      ["reading", false, true, false],
      ["listening", false, false, true],
    ]);
  });

  it("numa revisão, o step actual está concluído e o primeiro por fazer fica desbloqueado", () => {
    const states = lessonStepStates(steps, ["lesson_intro", "vocabulary", "grammar_in_context"], "vocabulary");
    expect(states.map((s) => [s.id, s.completed, s.current, s.locked])).toEqual([
      ["lesson_intro", true, false, false],
      ["vocabulary", true, true, false],
      ["grammar_in_context", true, false, false],
      ["reading", false, false, false],
      ["listening", false, false, true],
    ]);
  });
});

describe("nextLessonStepId", () => {
  it("devolve o step seguinte da unidade ou o Progress Check depois do último", () => {
    const steps = ["lesson_intro", "reading", "speaking"];
    expect(nextLessonStepId(steps, "lesson_intro")).toBe("reading");
    expect(nextLessonStepId(steps, "speaking")).toBe("progress_check");
    expect(nextLessonStepId(steps, "writing")).toBe("progress_check");
  });

  it("numa unidade em construção, depois do último step que existe não há nada", () => {
    const steps = ["lesson_intro"];
    expect(nextLessonStepId(steps, "lesson_intro", true)).toBeNull();
    expect(nextLessonStepId(["lesson_intro", "vocabulary"], "lesson_intro", true)).toBe("vocabulary");
  });
});
