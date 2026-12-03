/**
 * src/tests/liveAnnouncer.test.tsx
 *
 * LiveAnnouncer (components/common/LiveAnnouncer.tsx): as falas do
 * primeiro render não se anunciam; cada fala nova anuncia-se uma vez, sem o
 * negrito do markdown.
 */
import { afterEach, describe, expect, it } from "vitest";
import { act, cleanup, render } from "@testing-library/react";
import React from "react";
import { LiveAnnouncer } from "../components/common/LiveAnnouncer";

/** A região que o leitor de ecrã lê, dentro do que foi desenhado. */
const region = (container: HTMLElement) => container.querySelector('[aria-live="polite"]') as HTMLElement;
/** Deixa passar o tempo suficiente para o componente escrever na região. */
const tick = () => act(async () => {
  await new Promise((resolve) => setTimeout(resolve, 5));
});

describe("falas novas do bot", () => {
  afterEach(cleanup);

  it("não relê o que já lá estava e diz só a fala nova", async () => {
    const { container, rerender } = render(<LiveAnnouncer items={[{ id: 1, text: "Hello!" }]} />);
    await tick();
    expect(region(container).textContent).toBe("");
    rerender(<LiveAnnouncer items={[{ id: 1, text: "Hello!" }, { id: 2, text: "What is **your** name?" }]} />);
    await tick();
    expect(region(container).textContent).toBe("What is your name?");
  });
});
