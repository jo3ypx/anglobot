/**
 * src/tests/scriptFocus.test.tsx
 *
 * O foco acompanha a conversa numa lição (ScriptLessonView):
 * ao abrir, o foco não mexe; depois de uma acção, um cartão novo recebe o
 * foco no título.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, waitFor } from "@testing-library/react";
import React from "react";
import type { ScriptEvent, ScriptState } from "../lib/lessonScript";

vi.mock("../hooks/auth/useAuthFetch", () => ({
  useAuthFetch: () => vi.fn(() => Promise.resolve({ ok: true, json: () => Promise.resolve({ sections: [] }) })),
}));

/** Os eventos com que o step abre: uma fala e um cartão. */
const opening: ScriptEvent[] = [
  { id: 1, kind: "bot", text: "Hello!" },
  {
    id: 2,
    kind: "card",
    block_id: "c1",
    card: { sheet: "", section_id: "", title: "Countries", blocks: [{ type: "text", text: "Spain" }] },
    audio: null,
  } as ScriptEvent,
];
/** O cartão seguinte, que chega depois de o step já estar no ecrã. */
const next: ScriptEvent = {
  id: 3,
  kind: "card",
  block_id: "c2",
  card: { sheet: "", section_id: "", title: "Numbers", blocks: [{ type: "text", text: "one" }] },
  audio: null,
} as ScriptEvent;

/** Estado do step à espera que o aluno feche o primeiro cartão. */
const state: ScriptState = {
  waiting: "card",
  block_id: "c1",
  exercise_final: false,
  done: false,
  progress: { done: 1, total: 3 },
  objective: "",
};

/** A vista da lição com os eventos dados. */
async function view(events: ScriptEvent[]) {
  const { ScriptLessonView } = await import("../components/chat/lesson/script/ScriptLessonView");
  return (
    <ScriptLessonView
      events={events}
      state={state}
      busy={false}
      failed={false}
      onRetry={() => {}}
      unitId="A1-U1"
      level="A1"
      variant="UK"
      stepId="vocabulary"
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
    />
  );
}

describe("foco nas lições", () => {
  afterEach(cleanup);

  it("ao abrir não mexe; o cartão novo recebe o foco no título", async () => {
    const { rerender } = render(await view(opening));
    expect(document.activeElement).toBe(document.body);
    rerender(await view([...opening, next]));
    await waitFor(() => expect(document.activeElement?.textContent).toBe("Numbers"), { timeout: 4000 });
  });
});
