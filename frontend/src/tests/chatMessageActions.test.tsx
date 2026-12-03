/**
 * src/tests/chatMessageActions.test.tsx
 *
 * Os três botões por baixo de uma mensagem do chat mostram sempre o texto ao
 * lado do ícone. O de ler em voz alta escondia o seu durante a leitura e
 * ficava só com o ícone, o que encolhia o botão e tirava ao aluno a única
 * indicação visível do que o clique faz.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, cleanup, act } from "@testing-library/react";
import React from "react";
import ChatMessage from "../components/chat/ChatMessage";

// O `speak` verdadeiro pede o áudio ao Piper. Aqui guarda o `onEnd` que o
// componente lhe passa, para o teste decidir quando a leitura acaba.
const { speakCalls } = vi.hoisted(() => ({
  speakCalls: { onEnd: () => {} },
}));
vi.mock("../lib/tts", () => ({
  speak: vi.fn((_text: string, options: { onEnd?: () => void }) => {
    speakCalls.onEnd = options.onEnd ?? (() => {});
    return Promise.resolve();
  }),
  stopSpeech: vi.fn(),
}));

const { stableAuthFetch } = vi.hoisted(() => ({ stableAuthFetch: vi.fn() }));
vi.mock("../hooks/auth/useAuthFetch", () => ({
  useAuthFetch: () => stableAuthFetch,
}));

/** Desenha uma mensagem do bot com os três botões. A língua por omissão é en-GB. */
const renderMessage = () =>
  render(<ChatMessage text="Hello there." sender="ai" botVoice="en-GB-female-1" />);

/** O botão que tem este texto agora. */
const buttonWith = (label: string) => screen.getByText(label).closest("button");

describe("botões de uma mensagem do chat", () => {
  beforeEach(() => vi.clearAllMocks());
  afterEach(cleanup);

  it("mostra o texto dos três botões antes de qualquer leitura", () => {
    renderMessage();
    expect(screen.getByText("Read aloud")).toBeTruthy();
    expect(screen.getByText("Slow read")).toBeTruthy();
    expect(screen.getByText("Translate")).toBeTruthy();
  });

  it("durante a leitura troca o texto por «Stop» em vez de o esconder", async () => {
    renderMessage();
    const button = buttonWith("Read aloud");
    expect(button).not.toBeNull();

    await act(async () => {
      button!.click();
    });

    expect(screen.queryByText("Read aloud")).toBeNull();
    expect(screen.getByText("Stop")).toBeTruthy();
    expect(button!.getAttribute("aria-pressed")).toBe("true");
    // O texto continua lá: o botão nunca fica só com o ícone.
    expect(button!.textContent).toBe("Stop");
  });

  it("no fim da leitura o texto volta a «Read aloud»", async () => {
    renderMessage();
    const button = buttonWith("Read aloud");

    await act(async () => {
      button!.click();
    });
    await act(async () => {
      speakCalls.onEnd();
    });

    expect(screen.getByText("Read aloud")).toBeTruthy();
    expect(button!.getAttribute("aria-pressed")).toBe("false");
    expect(button!.textContent).toBe("Read aloud");
  });

  it("o botão de leitura lenta mantém o seu texto enquanto o outro lê", async () => {
    renderMessage();
    await act(async () => {
      buttonWith("Read aloud")!.click();
    });
    expect(screen.getByText("Slow read")).toBeTruthy();
  });
});
