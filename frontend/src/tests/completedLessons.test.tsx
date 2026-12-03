/**
 * src/tests/completedLessons.test.tsx
 *
 * Lições concluídas no perfil, em três camadas: a gaveta do nível, a gaveta da
 * unidade e uma linha por lição, com a data e o relatório do fim (gravado pelo
 * servidor ao concluir o step), desenhado pelo mesmo StepReport do modal do
 * fim, e o botão que abre o conteúdo da lição sem passar pelo roadmap.
 *
 * O que estes testes prendem, e que é a razão de terem sido reescritos: os
 * níveis aparecem pela ordem em que o servidor manda as unidades (da mais
 * recente para a mais antiga) e **só o primeiro nasce aberto**; a data de uma
 * unidade é a da sua lição mais recente e não a da conclusão da unidade; e as
 * lições dentro de uma unidade ficam pela ordem do roadmap, que é a excepção à
 * regra da data.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import React from "react";
import type { CompletedUnitDetail } from "../hooks/dashboard/profile/profileTypes";
import type { SummaryReport } from "../lib/lessonScript";
import { CompletedLessonsSection } from "../components/dashboard/profile/CompletedLessonsSection";

// O modal do conteúdo pede o material ao servidor e precisa do contexto de
// autenticação: aqui só interessa saber que a linha o abre com a unidade e o
// step certos, por isso entra um que escreve as duas coisas no ecrã.
vi.mock("../components/dashboard/roadmap/StepContentModal", () => ({
  StepContentModal: ({
    isOpen,
    unitCode,
    step,
  }: {
    isOpen: boolean;
    unitCode: string;
    step: string;
  }) =>
    isOpen ? (
      <div role="dialog" aria-label="conteudo">
        {unitCode}:{step}
      </div>
    ) : null,
}));

/** Relatório de um step concluído sem erros à primeira. */
const report: SummaryReport = {
  first_try: { correct: 9, total: 9 },
  feedback: { strong: ["present simple"], to_work_on: [] },
  objective: "name countries.",
};

/**
 * Uma unidade concluída com dois steps, um com relatório e outro sem.
 *
 * A data da conclusão da unidade é **de outro ano** que a das lições de
 * propósito: é o que deixa o teste distinguir a data que o cabeçalho mostra
 * (a da lição mais recente) da que não deve mostrar (a do Progress Check que
 * fechou a unidade).
 */
const unit: CompletedUnitDetail = {
  unit_code: "A1_U1",
  unit_title: "Hello!",
  unit_order: 1,
  level: "A1",
  unit_completed: true,
  completed_at: "2027-01-05T10:00:00Z",
  steps: ["lesson_intro", "vocabulary"],
  steps_detail: [
    { step_id: "lesson_intro", completed_at: "2026-09-17T09:30:00Z", report },
    { step_id: "vocabulary", completed_at: "2026-09-18T10:00:00Z", report: null },
  ],
};

/** Uma unidade de outro nível, mais recente: o servidor manda-a primeiro. */
const unitB1: CompletedUnitDetail = {
  unit_code: "B1_U1",
  unit_title: "Communicating",
  unit_order: 1,
  level: "B1",
  unit_completed: false,
  completed_at: null,
  steps: ["lesson_intro"],
  steps_detail: [
    { step_id: "lesson_intro", completed_at: "2026-10-03T08:00:00Z", report: null },
  ],
};

/** Desenha a secção com as unidades dadas e os adornos todos desligados. */
function renderSection(
  units: CompletedUnitDetail[],
  extra: { expandedKeys?: string[]; onToggle?: (key: string) => void } = {},
): void {
  render(
    <CompletedLessonsSectionHarness units={units} {...extra} />,
  );
}

/** Invólucro com o estado dos resumos abertos, que no Profile.tsx vive por cima. */
const CompletedLessonsSectionHarness: React.FC<{
  units: CompletedUnitDetail[];
  expandedKeys?: string[];
  onToggle?: (key: string) => void;
}> = ({ units, expandedKeys, onToggle }) => {
  const [expanded, setExpanded] = React.useState<string[]>(expandedKeys ?? []);
  return (
    <CompletedLessonsSection
      units={units}
      loading={false}
      infoOpen={false}
      onToggleInfo={() => {}}
      expandedKeys={expanded}
      onToggle={
        onToggle ??
        ((key) =>
          setExpanded((prev) =>
            prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key],
          ))
      }
      variant="UK"
    />
  );
};

/** A gaveta de uma unidade; as linhas só entram na árvore depois de aberta. */
function openUnit(nome: RegExp = /Unit 1 — Hello!/): void {
  fireEvent.click(screen.getByRole("button", { name: nome }));
}

/** A gaveta de um nível, pelo código dele. */
function levelDrawer(level: string): HTMLElement {
  return screen.getByRole("button", { name: new RegExp(`^${level}\\b`) });
}

describe("Lições concluídas", () => {
  afterEach(cleanup);

  it("shows one line per lesson, with its date and its report", () => {
    renderSection([unit]);
    openUnit();

    // Uma linha por lição, com o nome do step.
    expect(screen.getByText("Introduction")).toBeInTheDocument();
    expect(screen.getByText("Vocabulary")).toBeInTheDocument();

    // O número do canto conta as lições desenhadas, e não as unidades: com
    // duas lições numa unidade, o contador mostrava 1.
    expect(screen.getByText("2")).toBeInTheDocument();

    // O relatório está escondido até o aluno o pedir; só a lição que o tem
    // mostra o botão, com o nome da lição no nome do botão.
    expect(screen.queryByText(/name countries/)).toBeNull();
    const buttons = screen.getAllByRole("button", { name: "Show detailed feedback: Introduction" });
    expect(buttons).toHaveLength(1);
    expect(buttons[0].getAttribute("aria-expanded")).toBe("false");

    fireEvent.click(buttons[0]);
    expect(screen.getByText(/name countries/)).toBeInTheDocument();
    const open = screen.getByRole("button", { name: "Hide detailed feedback: Introduction" });
    expect(open.getAttribute("aria-expanded")).toBe("true");
    expect(document.getElementById(open.getAttribute("aria-controls") ?? "")).not.toBeNull();
  });

  it("falls back to the step names when there is no detail", () => {
    renderSection([{ ...unit, steps_detail: [] }]);
    openUnit();
    expect(screen.getByText("Introduction")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Show detailed feedback/ })).toBeNull();
    // Sem detalhe, o contador conta na mesma as lições que a lista desenha.
    expect(screen.getByText("2")).toBeInTheDocument();
  });

  it("conta as lições de uma unidade ainda por terminar", () => {
    // O caso do ecrã: cinco lições feitas numa unidade que ainda não fechou.
    // O contador vinha das unidades concluídas e mostrava zero.
    const steps = ["lesson_intro", "vocabulary", "grammar_in_context", "reading", "listening"];
    renderSection([{
      ...unit,
      unit_completed: false,
      completed_at: null,
      steps,
      steps_detail: steps.map((step_id) => ({ step_id, completed_at: null, report: null })),
    }]);
    expect(screen.getByText("5")).toBeInTheDocument();
    expect(screen.queryByText("0")).toBeNull();
  });

  it("abre e fecha as lições de cada unidade pelo cabeçalho", () => {
    renderSection([unit]);

    // Fechada, a unidade mostra o título e quantas lições tem; as linhas
    // existem no DOM mas estão fora da árvore de acessibilidade. O nível já
    // não aparece aqui: subiu para a gaveta por cima.
    const header = screen.getByRole("button", { name: /Unit 1 — Hello!/ });
    expect(header.getAttribute("aria-expanded")).toBe("false");
    expect(header).toHaveTextContent("2 lessons");
    expect(header).not.toHaveTextContent("A1");
    expect(screen.queryByRole("button", { name: /Lesson content/ })).toBeNull();

    fireEvent.click(header);
    expect(header.getAttribute("aria-expanded")).toBe("true");
    const panel = document.getElementById(header.getAttribute("aria-controls") ?? "");
    expect(panel).not.toBeNull();
    expect(panel?.hasAttribute("hidden")).toBe(false);
    expect(screen.getByRole("button", { name: "Lesson content: Vocabulary" })).toBeInTheDocument();

    fireEvent.click(header);
    expect(header.getAttribute("aria-expanded")).toBe("false");
    expect(screen.queryByRole("button", { name: /Lesson content/ })).toBeNull();
  });

  it("abre o conteúdo de uma lição sem passar pelo roadmap", async () => {
    renderSection([unit]);
    openUnit();

    // O botão do conteúdo está em todas as lições, com ou sem relatório
    // guardado: uma lição sem resumo tem material de estudo na mesma. O da
    // Introduction diz outra coisa, porque esse modal só traz os *can do*.
    expect(
      screen.getByRole("button", { name: "What you'll be able to do: Introduction" }),
    ).toBeInTheDocument();
    const lesson = screen.getByRole("button", { name: "Lesson content: Vocabulary" });
    expect(lesson).toBeInTheDocument();

    // Nenhum modal montado antes de ser pedido: são dezenas de linhas, e um
    // modal fechado por linha punha os efeitos de todos eles a correr.
    expect(screen.queryByRole("dialog")).toBeNull();

    // O modal abre com a unidade e o step da linha que o pediu.
    fireEvent.click(lesson);
    expect(await screen.findByRole("dialog")).toHaveTextContent("A1_U1:vocabulary");
  });

  it("agrupa por nível e só abre o primeiro", () => {
    // Pela ordem em que o servidor as manda: B1 é a mais recente.
    renderSection([unitB1, unit]);

    const b1 = levelDrawer("B1");
    const a1 = levelDrawer("A1");
    expect(b1.getAttribute("aria-expanded")).toBe("true");
    expect(a1.getAttribute("aria-expanded")).toBe("false");

    // A gaveta aberta mostra as suas unidades; a fechada tem-nas fora da
    // árvore de acessibilidade.
    expect(screen.getByRole("button", { name: /Unit 1 — Communicating/ })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Unit 1 — Hello!/ })).toBeNull();

    // E os níveis aparecem pela ordem em que o servidor os manda, que é a da
    // unidade mais recente de cada um.
    expect(b1.compareDocumentPosition(a1) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();

    // Abrir o A1 traz a unidade dele sem fechar o B1: as gavetas são
    // independentes.
    fireEvent.click(a1);
    expect(a1.getAttribute("aria-expanded")).toBe("true");
    expect(b1.getAttribute("aria-expanded")).toBe("true");
    expect(screen.getByRole("button", { name: /Unit 1 — Hello!/ })).toBeInTheDocument();
  });

  it("a data de uma unidade é a da lição mais recente, e não a da conclusão", () => {
    renderSection([unit]);
    const header = screen.getByRole("button", { name: /Unit 1 — Hello!/ });

    // A unidade fechou em 2027 (o Progress Check), e a lição mais recente é de
    // 2026. O cabeçalho tem de mostrar a segunda: é por ela que a lista está
    // ordenada, e é a única que corresponde a uma linha lá dentro.
    expect(header).toHaveTextContent("2026");
    expect(header).not.toHaveTextContent("2027");
    // A gaveta do nível mostra a mesma data, que é a da sua unidade mais recente.
    expect(levelDrawer("A1")).toHaveTextContent("2026");
  });

  it("as lições ficam pela ordem do roadmap, e não pela data", () => {
    // A Introdução é mais antiga do que o Vocabulário; a ordem do roadmap põe-na
    // à frente na mesma, que é a excepção à regra da data.
    renderSection([unit]);
    openUnit();
    const intro = screen.getByText("Introduction");
    const vocab = screen.getByText("Vocabulary");
    expect(intro.compareDocumentPosition(vocab) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });
});
