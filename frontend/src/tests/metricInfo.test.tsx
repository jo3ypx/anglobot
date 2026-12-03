/**
 * src/tests/metricInfo.test.tsx
 *
 * O ⓘ dos indicadores do perfil (components/dashboard/profile/InfoTile.tsx):
 * o nome do botão diz de que indicador é, abre e fecha a explicação no próprio
 * cartão, a face escondida sai da árvore de acessibilidade e Esc fecha e
 * devolve o foco ao botão.
 */
import { afterEach, describe, expect, it } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import React from "react";

describe("ⓘ dos indicadores", () => {
  afterEach(cleanup);

  it("abre e fecha a explicação no cartão", async () => {
    const { InfoTile } = await import("../components/dashboard/profile/InfoTile");
    const Harness: React.FC = () => {
      const [open, setOpen] = React.useState(false);
      return (
        <InfoTile
          id="total-words"
          icon={<span>icon</span>}
          value={42}
          label="Total Words"
          info="The words on the vocabulary sheets."
          open={open}
          onToggle={() => setOpen((value) => !value)}
        />
      );
    };
    render(<Harness />);

    const button = screen.getByRole("button", { name: "What is Total Words?" });
    expect(button.getAttribute("aria-expanded")).toBe("false");
    const panel = document.getElementById(button.getAttribute("aria-controls") ?? "");
    expect(panel?.getAttribute("aria-hidden")).toBe("true");

    fireEvent.click(button);
    const close = screen.getByRole("button", { name: "Close the explanation of Total Words" });
    expect(close.getAttribute("aria-expanded")).toBe("true");
    expect(panel?.getAttribute("aria-hidden")).toBe("false");

    fireEvent.keyDown(close, { key: "Escape" });
    expect(screen.getByRole("button", { name: "What is Total Words?" }).getAttribute("aria-expanded")).toBe("false");
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "What is Total Words?" }));
  });

  it("no título de uma secção, o ⓘ fica junto ao título e o contador no fim", async () => {
    const { InfoToggle } = await import("../components/dashboard/profile/InfoTile");
    const Harness: React.FC = () => {
      const [open, setOpen] = React.useState(false);
      return (
        <InfoToggle
          id="level-exams"
          metric="Level exams"
          info="Every level exam you have finished."
          open={open}
          onToggle={() => setOpen((value) => !value)}
          trailing={<span>3</span>}
        >
          <h3>Level exams</h3>
        </InfoToggle>
      );
    };
    render(<Harness />);

    const button = screen.getByRole("button", { name: "What is Level exams?" });
    const row = button.parentElement;
    // Título, depois o ⓘ, e o contador no fim: sem isto o contador empurrava
    // o botão para longe do título.
    expect(row?.children.length).toBe(3);
    expect(row?.children[0].textContent).toBe("Level exams");
    expect(row?.children[1]).toBe(button);
    expect(row?.children[2].textContent).toBe("3");

    fireEvent.click(button);
    const panel = document.getElementById(button.getAttribute("aria-controls") ?? "");
    expect(panel?.getAttribute("aria-hidden")).toBe("false");
    expect(panel?.textContent).toBe("Every level exam you have finished.");
    // O contador continua lá com a explicação aberta.
    expect(screen.getByText("3")).toBeInTheDocument();
  });

  it("sem trailing, a linha do título tem só o título e o ⓘ", async () => {
    const { InfoToggle } = await import("../components/dashboard/profile/InfoTile");
    render(
      <InfoToggle id="milestones" metric="Milestones" info="Your first steps." open={false} onToggle={() => {}}>
        <h3>Milestones</h3>
      </InfoToggle>,
    );
    const button = screen.getByRole("button", { name: "What is Milestones?" });
    expect(button.parentElement?.children.length).toBe(2);
  });
});
