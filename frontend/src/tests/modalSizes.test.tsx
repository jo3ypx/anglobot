/**
 * src/tests/modalSizes.test.tsx
 *
 * Largura dos modais: quatro medidas para a app inteira
 * (components/common/Modal.tsx). O conteúdo das lições ficava espremido numa
 * caixa de 576 px, com um segundo scroll lá dentro, e os outros modais tinham
 * cada um a sua largura.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { render, screen, cleanup } from "@testing-library/react";
import React from "react";

/** Pedidos autenticados: devolve sempre uma ficha vazia. */
const mockFetch = vi.fn(() =>
  Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ sections: [] }) }),
);
vi.mock("../hooks/auth/useAuthFetch", () => ({ useAuthFetch: () => mockFetch }));

describe("Modal", () => {
  afterEach(cleanup);

  it("uses the standard width by default", async () => {
    const { Modal } = await import("../components/common/Modal");
    render(
      <Modal isOpen={true}>
        <p>Conteúdo</p>
      </Modal>,
    );
    expect(screen.getByRole("dialog").className).toContain("max-w-xl");
  });

  it("has a wider box for reference content and the widest for a lesson step", async () => {
    const { Modal } = await import("../components/common/Modal");
    const { rerender } = render(
      <Modal isOpen={true} size="wide">
        <p>Conteúdo</p>
      </Modal>,
    );
    expect(screen.getByRole("dialog").className).toContain("max-w-3xl");

    rerender(
      <Modal isOpen={true} size="full">
        <p>Conteúdo</p>
      </Modal>,
    );
    expect(screen.getByRole("dialog").className).toContain("max-w-5xl");

    rerender(
      <Modal isOpen={true} size="compact">
        <p>Conteúdo</p>
      </Modal>,
    );
    expect(screen.getByRole("dialog").className).toContain("max-w-lg");
  });
});

describe("StepContentModal", () => {
  afterEach(cleanup);

  it("opens at the full width and scrolls only once", async () => {
    const { StepContentModal } = await import("../components/dashboard/roadmap/StepContentModal");
    render(
      <StepContentModal
        isOpen={true}
        onClose={() => {}}
        unitCode="A1-U1"
        unitTitle="Unit 1 — Hello!"
        step="vocabulary"
        stepLabel="Vocabulário"
        variant="UK"
      />,
    );
    const dialog = await screen.findByRole("dialog");
    expect(dialog.className).toContain("max-w-5xl");
    // Um só contentor com scroll: o do modal.
    expect(dialog.querySelectorAll(".overflow-y-auto")).toHaveLength(1);
  });
});
