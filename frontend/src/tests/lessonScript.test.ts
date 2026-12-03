/**
 * src/tests/lessonScript.test.ts
 *
 * Funções puras dos steps de lição com guião (lib/lessonScript.ts): reconhecer
 * um step com guião, sílaba acentuada das fichas, juntar eventos sem repetir e
 * o objectivo do step na língua da interface.
 */
import { describe, expect, it } from "vitest";
import {
  isScriptContext,
  mergeEvents,
  readableText,
  objectiveFor,
  stressedSyllables,
  type ScriptEvent,
} from "../lib/lessonScript";
import type { LessonContext } from "../types";

/** Contexto de lição com os campos fixos, mais o que o teste acrescentar. */
const context = (extra: Record<string, unknown>): LessonContext =>
  ({ unitTitle: "Hello!", topic: "t", cefr: "A1", variant: "UK", ...extra }) as LessonContext;

describe("isScriptContext", () => {
  it("reconhece só o motor 2", () => {
    expect(isScriptContext(context({ engine: 2 }))).toBe(true);
    expect(isScriptContext(context({ blocks: [] }))).toBe(false);
    expect(isScriptContext(null)).toBe(false);
  });
});

describe("stressedSyllables", () => {
  it("marca a sílaba acentuada", () => {
    expect(stressedSyllables({ text: "American", syllables: "A|mer|i|can", stress: 1 })).toEqual([
      { text: "A", stressed: false },
      { text: "mer", stressed: true },
      { text: "i", stressed: false },
      { text: "can", stressed: false },
    ]);
    expect(stressedSyllables({ text: "Spain" })).toBeNull();
    // Expressões com várias palavras: os espaços voltam (não "Goodmorning").
    expect(stressedSyllables({ text: "Good morning", syllables: "Good|mor|ning", stress: 1 })).toEqual([
      { text: "Good", stressed: false },
      { text: " ", stressed: false },
      { text: "mor", stressed: true },
      { text: "ning", stressed: false },
    ]);
  });
});


/** Evento de fecho de um step, com o relatório que o resumo lê. */
const summary: Extract<ScriptEvent, { kind: "summary" }> = {
  id: 9,
  kind: "summary",
  text: "Well done!",
  report: {
    first_try: { correct: 5, total: 6 },
    feedback: { strong: ["present simple"], to_work_on: ["articles"] },
    objective: "say countries.",
  },
};

describe("objectiveFor", () => {
  it("dá o objectivo na língua pedida e o inglês do guião sem tradução", () => {
    const report = { ...summary.report, objective_i18n: { "pt-PT": "dizer países." } };
    expect(objectiveFor(report, "pt-PT")).toBe("dizer países.");
    expect(objectiveFor(report, "en-GB")).toBe("say countries.");
    // Língua sem tradução no guião: fica o inglês, não fica vazio.
    expect(objectiveFor(report, "es")).toBe("say countries.");
    expect(objectiveFor(summary.report, "pt-PT")).toBe("say countries.");
  });
});

describe("mergeEvents", () => {
  it("junta por id, sem repetir, pela ordem", () => {
    const a: ScriptEvent = { id: 1, kind: "bot", text: "Hi" };
    const b: ScriptEvent = { id: 2, kind: "user", text: "Hello" };
    expect(mergeEvents([a], [b, a]).map((e) => e.id)).toEqual([1, 2]);
  });
});

describe("readableText", () => {
  it("junta o texto seguido e deixa de fora tabelas e palavras", () => {
    const text = readableText([
      { type: "text", text: "Hello." },
      { type: "words", items: ["one", "two"] },
      { type: "dialogue", lines: [{ speaker: "Kelly", text: "Are you Berkay?" }] },
      { type: "chat", messages: [{ name: "Vilma", text: "Hi!" }] },
      { type: "table", columns: ["A"], rows: [["x"]] },
    ]);
    expect(text).toBe("Hello.\n\nKelly: Are you Berkay?\n\nVilma: Hi!");
  });

  it("lê os perfis (posts) com o nome de cada pessoa, sem o título", () => {
    // No Reading do A2, os perfis do Now Photo! têm botões de ler e traduzir
    // no modal do step, como um chat.
    const text = readableText([
      {
        type: "posts",
        title: "Now Photo!",
        posts: [
          { name: "Suzi", text: "This is me in Rio de Janeiro." },
          { name: "James", text: "In this photo I'm chatting with my cousin." },
        ],
      },
    ]);
    expect(text).toBe("Suzi: This is me in Rio de Janeiro.\nJames: In this photo I'm chatting with my cousin.");
  });
});
