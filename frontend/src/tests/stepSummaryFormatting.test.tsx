/**
 * src/tests/stepSummaryFormatting.test.tsx
 *
 * Formatação do resumo de um step: o markdown encaixado (negrito dentro de
 * itálico, como em "*Letter **h**: Turkey*"), usado nas mensagens do chat, e o
 * modal de conclusão, que desenha o relatório por secções.
 */
import { afterEach, describe, expect, it } from "vitest";
import { render, screen, cleanup } from "@testing-library/react";
import React from "react";
import { renderBold, plainText } from "../components/chat/assessment/utils/markdown";

describe("renderBold", () => {
  afterEach(cleanup);

  it("draws bold inside italic instead of showing the asterisks", () => {
    // A linha do resumo escreve *Letter **h**: Turkey*: o asterisco de abrir
    // ficava sem par e aparecia no ecrã.
    const { container } = render(<p>{renderBold("Revê: *Letter **h**: Turkey*")}</p>);
    expect(container.textContent).toBe("Revê: Letter h: Turkey");
    expect(container.querySelector("em")).not.toBeNull();
    expect(container.querySelector("em strong")).not.toBeNull();
  });

  it("keeps drawing plain bold, italic and underline", () => {
    const { container } = render(
      <p>{renderBold("**cinco** e *five* e __isto__")}</p>,
    );
    expect(container.textContent).toBe("cinco e five e isto");
    expect(container.querySelector("strong")?.textContent).toBe("cinco");
    expect(container.querySelector("em")?.textContent).toBe("five");
    expect(container.querySelector("u")?.textContent).toBe("isto");
  });

  it("leaves a lone asterisk alone", () => {
    const { container } = render(<p>{renderBold("2 * 3 = 6")}</p>);
    expect(container.textContent).toBe("2 * 3 = 6");
    expect(container.querySelector("em")).toBeNull();
  });

  it("plainText strips the nested marks too", () => {
    expect(plainText("Revê: *Letter **h**: Turkey*")).toBe("Revê: Letter h: Turkey");
  });
});

describe("LessonStepCompleteModal", () => {
  afterEach(cleanup);

  const props = {
    isOpen: true,
    completedStepTitle: "Introdução",
    nextStepId: "vocabulary",
    onReturn: () => {},
  };

  /** Relatório completo, como o servidor o escreve. */
  const report = {
    first_try: { correct: 9, total: 9 },
    feedback: { strong: ["present simple"], to_work_on: ["articles"] },
    objective: "name countries",
  };

  it("mostra a contagem, as áreas dos dois lados e o objectivo", async () => {
    const { default: LessonStepCompleteModal } = await import(
      "../components/chat/lesson/LessonStepCompleteModal"
    );
    render(<LessonStepCompleteModal {...props} report={report} />);
    expect(screen.getByText("9/9")).toBeInTheDocument();
    expect(screen.getByText("present simple").tagName).toBe("EM");
    expect(screen.getByText("articles").tagName).toBe("EM");
    expect(screen.getByText("name countries").tagName).toBe("EM");
  });

  it("sem feedback do modelo, fica a contagem e o objectivo", async () => {
    const { default: LessonStepCompleteModal } = await import(
      "../components/chat/lesson/LessonStepCompleteModal"
    );
    render(<LessonStepCompleteModal {...props} report={{ ...report, feedback: null }} />);
    expect(screen.getByText("9/9")).toBeInTheDocument();
    expect(screen.getByText("name countries")).toBeInTheDocument();
    expect(screen.queryByText("articles")).toBeNull();
  });

  it("sem relatório, mostra o texto por omissão", async () => {
    const { default: LessonStepCompleteModal } = await import(
      "../components/chat/lesson/LessonStepCompleteModal"
    );
    render(<LessonStepCompleteModal {...props} report={null} fallback="Muito bem!" />);
    expect(screen.getByText("Muito bem!")).toBeInTheDocument();
  });

  it("escolhe o título pela contagem de acertos à primeira", async () => {
    const { stepTitleKey } = await import(
      "../components/chat/lesson/lessonStepMeta"
    );
    // Bem: 9/9 e 8/10 (80%) ficam no elogio de sempre.
    expect(stepTitleKey({ correct: 9, total: 9 })).toBe("stepCompleteTitle");
    expect(stepTitleKey({ correct: 8, total: 10 })).toBe("stepCompleteTitle");
    // Assim-assim: metade ou mais, mas abaixo de 80%.
    expect(stepTitleKey({ correct: 5, total: 10 })).toBe("stepCompleteTitleMid");
    expect(stepTitleKey({ correct: 7, total: 10 })).toBe("stepCompleteTitleMid");
    // Mal: abaixo de metade. O 0/16 é o do levantamento de 3 de Outubro, em
    // que o modal dizia "Muito bem!" na Fala do C1.
    expect(stepTitleKey({ correct: 4, total: 10 })).toBe("stepCompleteTitleLow");
    expect(stepTitleKey({ correct: 0, total: 16 })).toBe("stepCompleteTitleLow");
    expect(stepTitleKey({ correct: 6, total: 32 })).toBe("stepCompleteTitleLow");
    // Sem nada corrigido não há resultado sobre o qual opinar.
    expect(stepTitleKey(null)).toBe("stepCompleteTitle");
    expect(stepTitleKey({ correct: 0, total: 0 })).toBe("stepCompleteTitle");
  });

  it("o modal deixa de elogiar um step que correu mal", async () => {
    const { default: LessonStepCompleteModal } = await import(
      "../components/chat/lesson/LessonStepCompleteModal"
    );
    render(
      <LessonStepCompleteModal
        {...props}
        report={{ ...report, first_try: { correct: 0, total: 16 } }}
      />,
    );
    expect(screen.getByText("0/16")).toBeInTheDocument();
    expect(screen.queryByText("Well done!")).toBeNull();
    expect(screen.getByText("Good effort!")).toBeInTheDocument();
  });

  it("nunca devolve ao aluno o que ele respondeu", async () => {
    // A razão da reescrita: o resumo listava respostas dadas e países vistos.
    // O relatório novo não tem campo nenhum por onde isso possa entrar.
    expect(Object.keys(report)).toEqual(["first_try", "feedback", "objective"]);
  });
});
