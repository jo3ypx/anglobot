/**
 * src/tests/utils.test.ts
 *
 * Testes para utilitários puros — roadmapUtils, usePWA helpers.
 */

import { describe, it, expect } from "vitest";
import {
  stepIsCompleted,
  getUnitSteps,
  getProgressCheckStatus,
  levelIsExpanded,
  unitIsOpen,
} from "../../src/components/dashboard/roadmap/roadmapUtils";
import { canStartExam } from "../../src/hooks/pwa/usePWA";
import { pictureGroups } from "../lib/pictureGroups";
import type { ScriptEvent } from "../lib/lessonScript";
import type { RoadmapUnit } from "../hooks/dashboard/roadmap/useRoadmap";

/* ─── roadmapUtils ─────────────────────────────────────────────────────────── */

describe("getProgressCheckStatus", () => {
  const unit = { id: "A1_U1", lock_status: "current", steps: ["lesson_intro", "vocabulary"] } as unknown as RoadmapUnit;
  const done = ["A1_U1:lesson_intro", "A1_U1:vocabulary"];

  it("current only in the current unit with every step done", () => {
    expect(getProgressCheckStatus(unit, done, "A1_U1", "progress_check")).toBe("current");
    expect(getProgressCheckStatus(unit, done, "A1_U2", "lesson_intro")).toBe("locked");
    expect(getProgressCheckStatus(unit, ["A1_U1:lesson_intro"], "A1_U1", "vocabulary")).toBe("locked");
  });

  it("a unit with no steps never offers the progress check", () => {
    const empty = { ...unit, steps: [] } as unknown as RoadmapUnit;
    expect(getProgressCheckStatus(empty, [], "A1_U1", "lesson_intro")).toBe("locked");
  });

  it("completed once passed", () => {
    expect(getProgressCheckStatus(unit, [...done, "A1_U1:progress_check"], "A1_U2", "lesson_intro")).toBe("completed");
  });
});

describe("stepIsCompleted", () => {
  it("detects unitId:stepId format", () => {
    expect(stepIsCompleted(["A1_U1:vocabulary"], "A1_U1", "vocabulary")).toBe(
      true,
    );
  });

  it("ignores other formats: a step alone would mark it in every unit", () => {
    expect(stepIsCompleted(["vocabulary"], "A1_U1", "vocabulary")).toBe(false);
    expect(stepIsCompleted(["A1_U1/vocabulary"], "A1_U1", "vocabulary")).toBe(false);
    expect(stepIsCompleted(["A1_U2:vocabulary"], "A1_U1", "vocabulary")).toBe(false);
  });

  it("returns false when step not completed", () => {
    expect(
      stepIsCompleted(["A1_U1:grammar_in_context"], "A1_U1", "vocabulary"),
    ).toBe(false);
  });

  it("returns false for empty array", () => {
    expect(stepIsCompleted([], "A1_U1", "vocabulary")).toBe(false);
  });
});

describe("getUnitSteps", () => {
  it("returns unit steps if defined", () => {
    const unit: RoadmapUnit = {
      id: "A1_U1",
      title: "Unit 1",
      topic: "",
      order: 1,
      lock_status: "current",
      under_construction: false,
      steps: ["vocabulary", "reading"],
      conversation: {},
      exercise_types: [],
      assessment_types: [],
      variant_vocabulary: {},
    };
    expect(getUnitSteps(unit)).toEqual(["vocabulary", "reading"]);
  });

  it("returns no steps if the unit has none (no default list since session 31)", () => {
    const unit: RoadmapUnit = {
      id: "A1_U1",
      title: "Unit 1",
      topic: "",
      order: 1,
      lock_status: "current",
      under_construction: false,
      steps: [],
      conversation: {},
      exercise_types: [],
      assessment_types: [],
      variant_vocabulary: {},
    };
    expect(getUnitSteps(unit)).toEqual([]);
  });
});

/* ─── canStartExam ─────────────────────────────────────────────────────────── */

describe("canStartExam", () => {
  it("allows desktop", () => {
    expect(canStartExam("desktop")).toBe(true);
  });

  it("allows mobile-pwa", () => {
    expect(canStartExam("mobile-pwa")).toBe(true);
  });

  it("blocks mobile-browser", () => {
    expect(canStartExam("mobile-browser")).toBe(false);
  });
});

/* ─── OS TROÇOS DA FOTOGRAFIA ───────────────────────────────────────────────── */

describe("pictureGroups", () => {
  const ev = (id: number, kind: string) => ({ id, kind }) as unknown as ScriptEvent;

  it("dá à fotografia os blocos que falam dela, até ao cartão ou ao fim", () => {
    // A Introdução da unidade 2 do A1: a casa serve o momento aberto, a fala
    // que revela a resposta e o exercício que diz "look at the picture again".
    const grupos = pictureGroups([
      ev(1, "bot"), ev(2, "bot"), ev(3, "picture"), ev(4, "open"),
      ev(5, "bot"), ev(6, "exercise"), ev(7, "open"), ev(8, "summary"),
    ]);
    expect(grupos).toHaveLength(3);
    expect(grupos[0].picture).toBeNull();
    expect(grupos[1].picture?.id).toBe(3);
    expect(grupos[1].events.map((e) => e.id)).toEqual([4, 5, 6, 7]);
    // O resumo muda de assunto: fecha o troço e fica de fora dele.
    expect(grupos[2].picture).toBeNull();
    expect(grupos[2].events.map((e) => e.id)).toEqual([8]);
  });

  it("uma fotografia seguida de outra, e um cartão a fechar", () => {
    // A Gramática da unidade 1 do A1: duas fotografias e depois o cartão do
    // this/these, que já não é sobre elas.
    const grupos = pictureGroups([
      ev(1, "card"), ev(2, "picture"), ev(3, "picture"),
      ev(4, "open"), ev(5, "card"), ev(6, "exercise"),
    ]);
    expect(grupos.map((g) => g.picture?.id ?? null)).toEqual([null, 2, 3, null]);
    expect(grupos[1].events).toHaveLength(0);
    expect(grupos[2].events.map((e) => e.id)).toEqual([4]);
    expect(grupos[3].events.map((e) => e.id)).toEqual([5, 6]);
  });

  it("sem fotografias é um troço só, e nenhum evento se perde", () => {
    const eventos = [ev(1, "bot"), ev(2, "exercise"), ev(3, "card")];
    const grupos = pictureGroups(eventos);
    expect(grupos).toHaveLength(1);
    expect(grupos[0].picture).toBeNull();
    expect(grupos[0].events.map((e) => e.id)).toEqual([1, 2, 3]);
    expect(grupos[0].start).toBe(0);
  });
});

/* ─── O QUE ESTÁ ABERTO NO PERCURSO ─────────────────────────────────────────── */

describe("levelIsExpanded", () => {
  it("abre o nível actual, que é o último da lista", () => {
    expect(levelIsExpanded("C1", 3, 4, {})).toBe(true);
    // E só esse: os três de trás ficam fechados.
    expect([0, 1, 2].map((i) => levelIsExpanded(`L${i}`, i, 4, {}))).toEqual([
      false, false, false,
    ]);
  });

  it("o anterior ao actual nasce fechado", () => {
    // A regra de antes abria-o por omissão. Quem avança deixa unidades por
    // fechar atrás de si, e abrir os níveis todos é o amontoado que as gavetas
    // vieram resolver.
    expect(levelIsExpanded("B2", 2, 4, {})).toBe(false);
  });

  it("um nível com unidades por acabar nasce fechado na mesma", () => {
    // A regra não olha às unidades: só à posição e ao que o aluno tocou.
    expect(levelIsExpanded("A2", 1, 4, {})).toBe(false);
  });

  it("o que o aluno abriu à mão fica aberto", () => {
    expect(levelIsExpanded("A1", 0, 4, { A1: true })).toBe(true);
    expect(levelIsExpanded("A1", 0, 4, { A1: false })).toBe(false);
  });

  it("o nível actual ignora o que o aluno tenha tocado", () => {
    // O cabeçalho dele vem `disabled`, mas a regra não pode depender disso: é
    // nele que a âncora do step actual vive.
    expect(levelIsExpanded("C1", 3, 4, { C1: false })).toBe(true);
  });
});

describe("unitIsOpen", () => {
  it("a unidade actual está sempre aberta", () => {
    // É nela que vive a âncora do step actual; fechada, o botão de voltar à
    // lição não teria para onde fazer scroll.
    expect(unitIsOpen("A1_U2", "A1_U2", false, {})).toBe(true);
    expect(unitIsOpen("A1_U2", "A1_U2", false, { A1_U2: false })).toBe(true);
  });

  it("as outras nascem fechadas", () => {
    expect(unitIsOpen("A1_U1", "A1_U2", false, {})).toBe(false);
  });

  it("o que o aluno abriu à mão fica aberto", () => {
    expect(unitIsOpen("A1_U1", "A1_U2", false, { A1_U1: true })).toBe(true);
    expect(unitIsOpen("A1_U1", "A1_U2", false, { A1_U1: false })).toBe(false);
  });

  it("uma unidade em construção não é gaveta e fica aberta", () => {
    // Mostra os cartões que já tem e o blur a seguir: é o blur que explica o
    // percurso acabar ali, e não há nada para fechar.
    expect(unitIsOpen("B1_U3", "A1_U2", true, {})).toBe(true);
    expect(unitIsOpen("B1_U3", "A1_U2", true, { B1_U3: false })).toBe(true);
  });

  it("sem unidade actual, nenhuma abre sozinha", () => {
    // Acontece com o percurso concluído (current_unit_id a null).
    expect(unitIsOpen("C2_U4", null, false, {})).toBe(false);
  });
});
