/**
 * src/tests/dialogFocus.test.tsx
 *
 * useDialogFocus (hooks/ui/useDialogFocus.ts): leva o foco para dentro, dá a
 * volta com Tab, fecha com Esc e devolve o foco a quem o tinha. E o Modal
 * comum: um re-render do pai com um onClose novo não mexe no foco, e o
 * Tab lê os focáveis a cada tecla.
 */
import { afterEach, describe, expect, it } from "vitest";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import React, { useRef, useState } from "react";
import { useDialogFocus } from "../hooks/ui/useDialogFocus";
import { Modal } from "../components/common/Modal";

/** Um diálogo com dois botões, para o teste entrar e sair dele. */
const Harness: React.FC = () => {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useDialogFocus(ref, open, () => setOpen(false));
  return (
    <>
      <button onClick={() => setOpen(true)}>abrir</button>
      {open && (
        <div ref={ref} tabIndex={-1}>
          <button>primeiro</button>
          <button>último</button>
        </div>
      )}
    </>
  );
};

describe("foco dos diálogos próprios", () => {
  afterEach(cleanup);

  it("entra, dá a volta com Tab, fecha com Esc e devolve o foco", async () => {
    render(<Harness />);
    const opener = screen.getByRole("button", { name: "abrir" });
    opener.focus();
    fireEvent.click(opener);
    expect(document.activeElement?.textContent).toBe("primeiro");
    screen.getByRole("button", { name: "último" }).focus();
    fireEvent.keyDown(document.activeElement as Element, { key: "Tab" });
    expect(document.activeElement?.textContent).toBe("primeiro");
    fireEvent.keyDown(document.activeElement as Element, { key: "Tab", shiftKey: true });
    expect(document.activeElement?.textContent).toBe("último");
    fireEvent.keyDown(document.activeElement as Element, { key: "Escape" });
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 5));
    });
    expect(screen.queryByRole("button", { name: "primeiro" })).toBeNull();
    expect(document.activeElement).toBe(opener);
  });
});

describe("Modal comum", () => {
  afterEach(cleanup);

  it("um re-render do pai não volta a pôr o foco no primeiro botão", () => {
    const Parent: React.FC<{ extra: boolean; tick: number }> = ({ extra }) => (
      <Modal isOpen onClose={() => {}} labelledBy="m-title">
        <h2 id="m-title">título</h2>
        <button>um</button>
        <button>dois</button>
        {extra && <button>três</button>}
      </Modal>
    );
    const { rerender } = render(<Parent extra={false} tick={0} />);
    screen.getByRole("button", { name: "dois" }).focus();
    rerender(<Parent extra tick={1} />);
    expect(document.activeElement?.textContent).toBe("dois");
    // O botão que apareceu depois conta para o Tab.
    screen.getByRole("button", { name: "três" }).focus();
    fireEvent.keyDown(document.activeElement as Element, { key: "Tab" });
    expect(document.activeElement?.textContent).toBe("um");
  });
});
