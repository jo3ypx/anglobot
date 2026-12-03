/**
 * src/tests/scriptStepStart.test.tsx
 *
 * Arranque de um step com guião: o aluno lê as falas de abertura, vê o que vai
 * aprender e diz quando está pronto. A primeira mensagem e o primeiro
 * exercício não aparecem ao mesmo tempo, sem o aluno ter dito nada.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent, cleanup, waitFor } from "@testing-library/react";
import React from "react";
import type { ScriptEvent, ScriptState } from "../lib/lessonScript";

vi.mock("../hooks/auth/useAuthFetch", () => ({
  useAuthFetch: () => vi.fn(() => Promise.resolve({ ok: true, json: () => Promise.resolve({}) })),
}));

/** Duas falas e o exercício que vem a seguir a elas. */
const events: ScriptEvent[] = [
  { id: 1, kind: "bot", text: "Welcome to the Speaking lesson!" },
  { id: 2, kind: "bot", text: "Look at the times. Which part of the day is it?" },
  {
    id: 3,
    kind: "exercise",
    block_id: "times",
    exercise_type: "gap_word_box",
    content: {
      topic: "Greeting people",
      instructions: "Complete the times of day.",
      box: ["morning"],
      questions: [{ number: 1, stem: "7 am – 12 pm = [[1]]" }],
    } as never,
    result: null,
  },
];

/** Estado do step à espera da resposta ao exercício. */
const state: ScriptState = {
  waiting: "exercise",
  block_id: "times",
  exercise_final: false,
  done: false,
  progress: { done: 0, total: 3 },
  objective: "greet people, introduce a friend and say how you are.",
};

/** Monta a vista da lição, com as propriedades que o teste quiser trocar. */
async function renderView(props: Partial<Record<string, unknown>> = {}) {
  const { ScriptLessonView } = await import("../components/chat/lesson/script/ScriptLessonView");
  return render(
    <ScriptLessonView
      events={events}
      state={state}
      busy={false}
      failed={false}
      onRetry={() => {}}
      unitId="A1-U1"
      level="A1"
      variant="UK"
      stepId="speaking"
      readOnly={false}
      onContinue={() => {}}
      onGrade={() => Promise.resolve({} as never)}
      onSpokenTurn={() => Promise.resolve({} as never)}
      onSpokenFinish={() => Promise.resolve({} as never)}
      onWritingFeedback={() => Promise.resolve({} as never)}
      onUseSentence={() => {}}
      actionFailed={false}
      onDismissActionFailed={() => {}}
      onFinish={() => {}}
      nativeLanguage="pt-PT"
      userAvatar={null}
      userNames={{ firstName: "Rita", lastName: "Costa", username: "rita" }}
      botVoice={null}
      {...props}
    />,
  );
}

describe("ScriptLessonView — arranque do step", () => {
  afterEach(cleanup);

  it("holds the exercise back until the learner says they are ready", async () => {
    await renderView();

    // Antes do clique: as boas-vindas e a pergunta, e mais nada.
    await screen.findByText("Welcome to the Speaking lesson!");
    expect(screen.getByText("Are you ready?")).toBeInTheDocument();
    expect(screen.queryByText(/In this part you'll learn to/)).toBeNull();
    expect(screen.queryByText("Look at the times. Which part of the day is it?")).toBeNull();
    expect(screen.queryByText("Complete the times of day.")).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Let's do it!" }));

    // Depois: a fala de abertura, o objectivo e só então a tarefa.
    await screen.findByText("Complete the times of day.");
    expect(screen.getByText(/In this part you'll learn to greet people/)).toBeInTheDocument();
    expect(screen.getByText("Look at the times. Which part of the day is it?")).toBeInTheDocument();
  });

  it("waits without starting when the learner asks for a moment", async () => {
    await renderView();

    await screen.findByText("Welcome to the Speaking lesson!");
    fireEvent.click(screen.getByRole("button", { name: "Give me a moment" }));
    await screen.findByText(/take your time/i);
    expect(screen.queryByText("Complete the times of day.")).toBeNull();

    // Os botões voltam a ficar activos para começar quando quiser.
    await waitFor(
      () => expect(screen.getByRole("button", { name: "Let's do it!" })).not.toBeDisabled(),
      { timeout: 4000 },
    );
    fireEvent.click(screen.getByRole("button", { name: "Let's do it!" }));
    await screen.findByText("Complete the times of day.");
  });

  it("does not ask again in the middle of the step, nor when reviewing", async () => {
    const started: ScriptState = { ...state, progress: { done: 1, total: 3 } };
    const { unmount } = await renderView({ state: started });
    await screen.findByText("Complete the times of day.");
    expect(screen.queryByRole("button", { name: "Let's do it!" })).toBeNull();
    unmount();

    await renderView({ readOnly: true });
    await screen.findByText("Complete the times of day.");
    expect(screen.queryByRole("button", { name: "Let's do it!" })).toBeNull();
  });
});
