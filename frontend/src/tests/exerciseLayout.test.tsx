/**
 * src/tests/exerciseLayout.test.tsx
 *
 * Testes das peças de layout que mantêm à vista o material de referência dos
 * exercícios: ReferenceSplit (interruptor dos ecrãs estreitos), GapSelect
 * (selector numa lacuna) e os exercícios que os usam — MultipleChoiceCloze e
 * ReadingGappedTextOptions (letra já usada indisponível nas outras lacunas) —,
 * mais a opção escolhida escrita no lugar da lacuna, no exame e no Progress
 * Check.
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent, within } from "@testing-library/react";
import React from "react";
import type { ExamExercise } from "../hooks/chat/exam/examTypes";

/* ─── ReferenceSplit ───────────────────────────────────────────────────────── */

describe("ReferenceSplit", () => {
  it("shows the reference first and switches views without unmounting", async () => {
    const { ReferenceSplit } = await import(
      "../components/chat/assessment/shared/ui/ReferenceSplit"
    );
    render(
      <ReferenceSplit reference={<p>Reference text</p>} referenceLabel="Text" mainLabel="Questions">
        <input aria-label="Answer" defaultValue="kept" />
      </ReferenceSplit>,
    );

    const textButton = screen.getByRole("button", { name: "Text" });
    const questionsButton = screen.getByRole("button", { name: "Questions" });
    expect(textButton).toHaveAttribute("aria-pressed", "true");
    expect(questionsButton).toHaveAttribute("aria-pressed", "false");

    const referenceSection = screen.getByText("Reference text").closest("section");
    const answer = screen.getByLabelText("Answer") as HTMLInputElement;
    expect(referenceSection).not.toHaveClass("hidden");
    expect(answer.closest("section")).toHaveClass("hidden");

    fireEvent.click(questionsButton);
    expect(questionsButton).toHaveAttribute("aria-pressed", "true");
    expect(referenceSection).toHaveClass("hidden");
    expect(answer.closest("section")).not.toHaveClass("hidden");
    expect(answer.value).toBe("kept");
  });

  it("puts the reference after the answers when it is on the right", async () => {
    const { ReferenceSplit } = await import(
      "../components/chat/assessment/shared/ui/ReferenceSplit"
    );
    const { container } = render(
      <ReferenceSplit
        reference={<p>Options</p>}
        referenceLabel="Options"
        mainLabel="Text"
        referenceSide="right"
        defaultView="main"
      >
        <p>Gapped text</p>
      </ReferenceSplit>,
    );
    const sections = container.querySelectorAll("section");
    expect(sections[0]).toHaveTextContent("Gapped text");
    expect(sections[1]).toHaveTextContent("Options");
    expect(screen.getByRole("button", { name: "Text" })).toHaveAttribute("aria-pressed", "true");
  });
});

/* ─── GapSelect ────────────────────────────────────────────────────────────── */

describe("GapSelect", () => {
  it("reports the chosen value and keeps disabled options unavailable", async () => {
    const { GapSelect } = await import(
      "../components/chat/assessment/shared/ui/GapSelect"
    );
    const onChange = vi.fn();
    render(
      <GapSelect
        value=""
        onChange={onChange}
        ariaLabel="Gap 1"
        placeholder="Choose"
        options={[
          { value: "A", label: "A. first" },
          { value: "B", label: "B. second", disabled: true },
        ]}
      />,
    );
    const select = screen.getByRole("combobox", { name: "Gap 1" });
    fireEvent.change(select, { target: { value: "A" } });
    expect(onChange).toHaveBeenCalledWith("A");
    expect(within(select).getByRole("option", { name: "B. second" })).toBeDisabled();
  });
});

/* ─── MultipleChoiceCloze ──────────────────────────────────────────────────── */

describe("MultipleChoiceCloze", () => {
  it("renders one selector per gap inside the text", async () => {
    const { MultipleChoiceCloze } = await import(
      "../components/chat/assessment/exam/exercises/reading_use_of_english/MultipleChoiceCloze"
    );
    const onSelect = vi.fn();
    const exercise = {
      exercise_number: 5,
      exercise_type: "multiple_choice_cloze",
      instructions: "",
      content: {
        title: "A trip",
        text: "We [[1]] to the beach and [[2]] a picnic.",
        questions: [
          { number: 1, options: { A: "went", B: "gone" }, answer: "" },
          { number: 2, options: { A: "had", B: "made" }, answer: "" },
        ],
      },
    } as ExamExercise;
    render(<MultipleChoiceCloze exercise={exercise} answers={{}} onSelect={onSelect} />);

    const selects = screen.getAllByRole("combobox");
    expect(selects).toHaveLength(2);
    fireEvent.change(selects[1], { target: { value: "B" } });
    expect(onSelect).toHaveBeenCalledWith("5-2", "B");
  });
});

/* ─── Spidergram ───────────────────────────────────────────────────────────── */

describe("SpidergramCard", () => {
  it("draws each line between the two borders, never inside the boxes", async () => {
    const { spidergramNodes } = await import("../lib/spidergram");
    const centre = { x: 320, y: 230 };
    const centreHalf = { x: 110, y: 50 };
    const nodeHalf = { x: 80, y: 32 };
    const nodes = spidergramNodes(
      ["one", "two", "three", "four", "five"],
      centre,
      { x: 240, y: 198 },
      centreHalf,
      nodeHalf,
    );
    const inside = (
      p: { x: number; y: number },
      c: { x: number; y: number },
      h: { x: number; y: number },
    ) => Math.abs(p.x - c.x) <= h.x && Math.abs(p.y - c.y) <= h.y;

    // O fundo das caixas é semitransparente: uma linha de centro a centro
    // aparece por baixo do texto dos dois lados.
    for (const node of nodes) {
      expect(inside(node.from, centre, centreHalf)).toBe(false);
      expect(inside(node.to, { x: node.x, y: node.y }, nodeHalf)).toBe(false);
      expect(inside(node.from, { x: node.x, y: node.y }, nodeHalf)).toBe(false);
      expect(inside(node.to, centre, centreHalf)).toBe(false);
    }
    // A primeira caixa fica no topo, e a linha sai da moldura com a folga.
    expect(nodes[0].x).toBeCloseTo(centre.x);
    expect(nodes[0].y).toBeLessThan(centre.y);
    expect(centre.y - nodes[0].from.y).toBeCloseTo(centreHalf.y + 6);
  });
});

/* ─── A opção escolhida no lugar da lacuna ─────────────────────────────────── */

describe("GrammarMultipleChoice", () => {
  const exercise = {
    exercise_number: 3,
    exercise_type: "grammar_multiple_choice",
    instructions: "",
    content: {
      questions: [
        { number: 1, stem: "She [[1]] to work by bus.", options: { A: "go", B: "goes" } },
        { number: 2, stem: "They [[2]] late yesterday.", options: { A: "arrive", B: "arrived" } },
      ],
    },
  } as unknown as ExamExercise;

  it("writes the chosen option in the gap and leaves the others blank", async () => {
    const { GrammarMultipleChoice } = await import(
      "../components/chat/assessment/exam/exercises/reading_use_of_english/GrammarMultipleChoice"
    );
    // Sem resposta, a lacuna é um traço; com ela, a frase lê-se completa — o
    // aluno carregava na opção e a frase ficava por completar.
    const { container } = render(
      <GrammarMultipleChoice exercise={exercise} answers={{ "3-1": "B" }} onSelect={() => {}} />,
    );
    const filled = [...container.querySelectorAll(".gap-fill-chosen")].map((n) => n.textContent);
    expect(filled).toEqual(["goes"]);
    expect(container.querySelectorAll(".gap-fill-blank")).toHaveLength(1);
  });
});

describe("Progress Check MultipleChoiceReading", () => {
  it("writes the chosen option in the gap of the text, which is in the other column", async () => {
    const { MultipleChoiceReading } = await import(
      "../components/chat/assessment/progress_check/exercises/reading_use_of_english/MultipleChoiceReading"
    );
    const exercise = {
      exercise_number: 2,
      exercise_type: "multiple_choice_reading",
      instructions: "",
      content: {
        text: "The museum [[1]] at nine and [[2]] all day.",
        questions: [
          { number: 1, stem: "", options: { A: "open", B: "opens" } },
          { number: 2, stem: "", options: { A: "stays", B: "stay" } },
        ],
      },
    } as unknown as ExamExercise;
    const { container } = render(
      <MultipleChoiceReading exercise={exercise} answers={{ "2-2": "A" }} onSelect={() => {}} />,
    );
    const filled = [...container.querySelectorAll(".gap-fill-chosen")].map((n) => n.textContent);
    expect(filled).toEqual(["stays"]);
    expect(container.querySelectorAll(".gap-fill-blank")).toHaveLength(1);
  });
});

/* ─── ReadingGappedTextOptions ─────────────────────────────────────────────── */

describe("ReadingGappedTextOptions", () => {
  it("lists each sentence once and blocks a used letter in the other gaps", async () => {
    const { ReadingGappedTextOptions } = await import(
      "../components/chat/assessment/exam/exercises/reading_use_of_english/ReadingGappedTextOptions"
    );
    const longSentence = "This sentence is much longer than forty characters and must not be cut.";
    const exercise = {
      exercise_number: 4,
      exercise_type: "reading_gapped_text_options",
      instructions: "",
      content: {
        text: "Start [[1]] middle [[2]] end.",
        options: { A: longSentence, B: "Short one." },
        gaps: [{ number: 1 }, { number: 2 }],
        allow_repeats: false,
      },
    } as ExamExercise;
    render(
      <ReadingGappedTextOptions exercise={exercise} answers={{ "4-1": "A" }} onSelect={() => {}} />,
    );

    expect(screen.getAllByText(longSentence)).toHaveLength(1);
    const selects = screen.getAllByRole("combobox");
    expect(selects).toHaveLength(2);
    expect(within(selects[1]).getByRole("option", { name: `A. ${longSentence}` })).toBeDisabled();
    expect(within(selects[0]).getByRole("option", { name: `A. ${longSentence}` })).not.toBeDisabled();
  });
});
