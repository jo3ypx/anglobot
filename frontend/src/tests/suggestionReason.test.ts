/**
 * src/tests/suggestionReason.test.ts
 *
 * O texto dos motivos do *Suggested for you* (lib/suggestionReason.ts), com as
 * traduções reais em português europeu.
 */
import { describe, expect, it } from "vitest";
import { suggestionReasonText, type Suggestion } from "../lib/suggestionReason";
import { translateTo } from "../i18n/translate";

/** Traduz uma chave em português europeu, a língua em que as asserções estão escritas. */
const t = (key: string) => translateTo("pt-PT", key);
/** Sugestão de partida; cada teste troca-lhe só o `reason` que quer verificar. */
const base: Suggestion = {
  kind: "review", skill: "grammar", exercise_id: 7, unit_code: "A1_U1", unit_title: "Greetings", topic: "be",
  reason: { code: "less_practised" },
};

describe("motivos das sugestões", () => {
  it("custou-te na lição, com os acertos do step", () => {
    const text = suggestionReasonText({ ...base, reason: { code: "lesson_miss", score: 4, max_score: 6 } }, t);
    expect(text).toBe("Custou-te na lição de gramática: 4 de 6 certas");
  });

  it("material guardado, com o título da unidade", () => {
    expect(suggestionReasonText({ ...base, reason: { code: "saved_material" } }, t)).toBe(
      "Guardaste material de gramática de “Greetings”",
    );
  });

  it("sem título, usa o código da unidade", () => {
    const text = suggestionReasonText({ ...base, unit_title: "", reason: { code: "saved_material" } }, t);
    expect(text).toContain("A1_U1");
  });

  it("nota baixa, com os acertos e o tema", () => {
    expect(suggestionReasonText({ ...base, reason: { code: "low_score", score: 1, max_score: 5 } }, t)).toBe(
      "1 de 5 certas em “be”",
    );
  });
});
