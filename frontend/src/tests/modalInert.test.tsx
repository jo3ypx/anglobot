/**
 * src/tests/modalInert.test.tsx
 *
 * O que fica por baixo de um diálogo aberto
 * (components/common/Modal.tsx).
 *
 * O prender do foco guarda o teclado, mas sozinho não chega: sem `inert`, o
 * conteúdo por trás continua a existir para um leitor de ecrã e para uma
 * ferramenta automática de acessibilidade, que passa a contar também os erros
 * do formulário de baixo e devolve números inflacionados.
 *
 * O que estes testes prendem:
 *
 *  - com o diálogo aberto, a raiz da aplicação fica **inerte**;
 *  - fechado, deixa de estar — e não fica inerte para sempre;
 *  - o diálogo em si **não** fica inerte, porque vive num portal fora da raiz.
 */
import { afterEach, describe, expect, it } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import React from "react";
import { Modal } from "../components/common/Modal";

/** Monta a raiz da aplicação, que é o que o diálogo torna inerte. */
const comRaiz = (children: React.ReactNode) => {
  const root = document.createElement("div");
  root.id = "root";
  document.body.appendChild(root);
  return render(<div>{children}</div>, { container: root });
};

afterEach(() => {
  cleanup();
  document.getElementById("root")?.remove();
});

describe("o fundo de um diálogo aberto", () => {
  it("makes the application root inert while the dialog is open", () => {
    comRaiz(
      <Modal isOpen onClose={() => {}}>
        <p>Tens a certeza?</p>
      </Modal>,
    );

    expect(document.getElementById("root")).toHaveAttribute("inert");
  });

  it("leaves the dialog itself reachable, because it lives outside the root", () => {
    comRaiz(
      <Modal isOpen onClose={() => {}}>
        <p>Tens a certeza?</p>
      </Modal>,
    );

    // O conteúdo do diálogo é filho do <body>, não da raiz: inerte a raiz,
    // ele continua a ser lido e a receber foco.
    const conteudo = screen.getByText("Tens a certeza?");
    expect(document.getElementById("root")?.contains(conteudo)).toBe(false);
  });

  it("does not leave the root inert once the dialog is gone", () => {
    const { unmount } = comRaiz(
      <Modal isOpen onClose={() => {}}>
        <p>Tens a certeza?</p>
      </Modal>,
    );

    unmount();

    expect(document.getElementById("root")).not.toHaveAttribute("inert");
  });
});
