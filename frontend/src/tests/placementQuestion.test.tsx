/**
 * src/tests/placementQuestion.test.tsx
 *
 * Teste de nivelamento: cartão da pergunta (lacunas [[N]] desenhadas, opção
 * escolhida dentro da lacuna, falas de um diálogo em linhas separadas,
 * instrução única sem a competência avaliada) e detecção do refresh por
 * página (isReloadOfPath), que decide se o aluno é devolvido ao início do
 * onboarding.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import React from "react";
import type { PlacementQuestion } from "../types";

/** Pergunta de escolha múltipla com uma lacuna no enunciado. */
const question: PlacementQuestion = {
  id: 1,
  question: "I don't speak English [[1]].",
  question_type: "multiple_choice",
  options: { A: "very good", B: "well", C: "goodly" },
};

/** A mesma pergunta com um enunciado de leitura, em várias linhas e com negrito. */
const readingQuestion: PlacementQuestion = {
  ...question,
  question: "Read the text and answer:\n\n- **first** point\n- second point",
  options: { A: "yes", B: "no" },
};

describe("PlacementQuestionCard", () => {
  afterEach(cleanup);

  it("draws the gap instead of the [[1]] marker", async () => {
    const { PlacementQuestionCard } = await import(
      "../components/chat/assessment/placement/PlacementQuestionCard"
    );
    render(
      <PlacementQuestionCard
        question={question}
        shuffledOptions={[["B", "well"], ["A", "very good"], ["C", "goodly"]]}
        onSelectOption={() => {}}
        inputText=""
        onInputChange={() => {}}
        onSend={() => {}}
      />,
    );
    expect(document.body.textContent).not.toContain("[[1]]");
    expect(screen.getByText(/I don't speak English/)).toBeInTheDocument();
  });

  it("keeps each line of a dialogue on its own line", async () => {
    const { PlacementQuestionCard } = await import(
      "../components/chat/assessment/placement/PlacementQuestionCard"
    );
    render(
      <PlacementQuestionCard
        question={{ ...question, question: "A: Can I help you?\nB: No, thank you, I [[1]]." }}
        shuffledOptions={[["A", "am only looking"]]}
        onSelectOption={() => {}}
        inputText=""
        onInputChange={() => {}}
        onSend={() => {}}
      />,
    );
    // A quebra de linha dos dados chega ao DOM e o parágrafo mostra-a
    // (white-space: pre-line): sem ela, o "B:" sai colado ao "A:".
    const stem = screen.getByText(/Can I help you\?/);
    expect(stem.textContent).toContain("you?\nB:");
    expect(stem).toHaveClass("whitespace-pre-line");
  });

  it("puts the chosen option inside the gap and marks the button", async () => {
    const { PlacementQuestionCard } = await import(
      "../components/chat/assessment/placement/PlacementQuestionCard"
    );
    const onSelectOption = vi.fn();
    render(
      <PlacementQuestionCard
        question={question}
        shuffledOptions={[["B", "well"], ["A", "very good"], ["C", "goodly"]]}
        onSelectOption={onSelectOption}
        inputText=""
        onInputChange={() => {}}
        onSend={() => {}}
      />,
    );
    const chosen = screen.getByRole("button", { name: /well/ });
    fireEvent.click(chosen);
    expect(onSelectOption).toHaveBeenCalledWith("B");
    expect(chosen).toHaveAttribute("aria-pressed", "true");
    // a palavra escolhida passa a aparecer duas vezes: no botão e na lacuna
    expect(screen.getAllByText("well").length).toBe(2);
  });

  it("shows one instruction and never the skill being measured", async () => {
    const { PlacementQuestionCard } = await import(
      "../components/chat/assessment/placement/PlacementQuestionCard"
    );
    render(
      <PlacementQuestionCard
        question={question}
        shuffledOptions={[["A", "very good"]]}
        onSelectOption={() => {}}
        inputText=""
        onInputChange={() => {}}
        onSend={() => {}}
      />,
    );
    expect(screen.getByText("Choose the answer that fits best")).toBeInTheDocument();
    expect(document.body.textContent?.toLowerCase()).not.toContain("vocabulary");
    expect(document.body.textContent?.toLowerCase()).not.toContain("placement task");
  });

  it("keeps markdown in a question without gaps", async () => {
    const { PlacementQuestionCard } = await import(
      "../components/chat/assessment/placement/PlacementQuestionCard"
    );
    render(
      <PlacementQuestionCard
        question={readingQuestion}
        shuffledOptions={[["A", "yes"], ["B", "no"]]}
        onSelectOption={() => {}}
        inputText=""
        onInputChange={() => {}}
        onSend={() => {}}
      />,
    );
    expect(document.querySelectorAll("li")).toHaveLength(2);
    expect(screen.getByText("first")).toBeInTheDocument();
  });
});

describe("isReloadOfPath", () => {
  beforeEach(() => {
    vi.resetModules();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  /**
   * Carrega o módulo com a entrada de navegação dada pelo browser. Só o
   * getEntriesByType é substituído: trocar o performance inteiro tira-lhe o
   * now(), de que o próprio vitest precisa durante o import.
   *
   * @param type Como o documento foi carregado ("reload", "navigate").
   * @param url URL do documento carregado.
   */
  const load = async (type: string, url: string) => {
    vi.spyOn(performance, "getEntriesByType").mockReturnValue([
      { type, name: url } as unknown as PerformanceEntry,
    ]);
    return await import("../hooks/chat/assessment/assessmentSessionStorage");
  };

  it("a refresh counts only for the page that was reloaded", async () => {
    const { isReloadOfPath } = await load("reload", "http://localhost/");
    expect(isReloadOfPath("/")).toBe(true);
    expect(isReloadOfPath("/onboarding/placement")).toBe(false);
  });

  it("a refresh of the placement page counts for it", async () => {
    const { isReloadOfPath } = await load(
      "reload",
      "http://localhost/onboarding/placement",
    );
    expect(isReloadOfPath("/onboarding/placement")).toBe(true);
    expect(isReloadOfPath("/")).toBe(false);
  });

  // Este módulo viaja num pedaço de código à parte, avaliado quando a página
  // que o usa abre: nesse instante o location é já o dela. A decisão sai da
  // entrada de navegação, que continua a descrever o documento carregado, e
  // não de uma leitura do location feita na importação.
  it("navigating to a page is not a refresh of it", async () => {
    const { isReloadOfPath } = await load("reload", "http://localhost/");
    window.history.pushState({}, "", "/level-exam/A2");
    expect(isReloadOfPath("/level-exam/A2")).toBe(false);
    window.history.pushState({}, "", "/");
  });

  it("without a refresh no page counts as reloaded", async () => {
    const { isReloadOfPath } = await load("navigate", "http://localhost/");
    expect(isReloadOfPath("/")).toBe(false);
    expect(isReloadOfPath("/onboarding/placement")).toBe(false);
  });
});
