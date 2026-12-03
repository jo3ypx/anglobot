/**
 * src/tests/collaborativeTaskClosing.test.tsx
 *
 * O fecho da última secção das duas tarefas colaborativas do Speaking do exame
 * (components/chat/assessment/exam/exercises/speaking/CollaborativeTask.tsx e
 * IllustratedCollaborativeTask.tsx).
 *
 * Estes dois não usam a sequência de perguntas partilhada — têm secções em vez
 * de uma sequência —, e por isso o fecho tem de ser provado aqui à parte.
 *
 * O que estes testes prendem:
 *
 *  - na última secção há um botão que **fecha a parte**, e ele só aparece
 *    quando já não há secção para onde avançar;
 *  - fechado, fica no ecrã a **frase de fecho do interlocutor**, a mesma que a
 *    sequência partilhada usa. Sem ela o candidato responde à última pergunta
 *    e fica no ecrã sem sinal de que acabou;
 *  - o botão **só abre com uma participação**: sem nenhuma resposta na
 *    discussão final não há nada a fechar.
 *
 * O jsdom não tem MediaRecorder: o campo de voz é substituído por um campo de
 * texto, como nos outros testes de exercícios falados. A abertura do diálogo é
 * substituída porque chama o servidor ao montar.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import React, { useState } from "react";
import { CollaborativeTask } from "../components/chat/assessment/exam/exercises/speaking/CollaborativeTask";
import { IllustratedCollaborativeTask } from "../components/chat/assessment/exam/exercises/speaking/IllustratedCollaborativeTask";
import type { ExamExercise } from "../hooks/chat/exam/examTypes";

const { mockFetch } = vi.hoisted(() => ({ mockFetch: vi.fn() }));

vi.mock("../hooks/auth/useAuthFetch", () => ({ useAuthFetch: () => mockFetch }));

// A abertura do interlocutor chama o servidor ao montar o cartão. Sem este
// substituto, montar o componente dispara um pedido por teste.
vi.mock("../hooks/chat/assessment/useDialogueOpening", () => ({
  useDialogueOpening: () => {},
}));

vi.mock("../components/chat/assessment/shared/ui/SpeechToTextField", () => ({
  SpeechToTextField: ({
    value,
    onChange,
    onTranscriptReady,
    questionKey,
  }: {
    value: string;
    onChange: (val: string) => void;
    onTranscriptReady?: (transcript: string) => void;
    questionKey: string;
  }) => (
    <button
      type="button"
      data-testid={`record-${questionKey}`}
      data-value={value}
      onClick={() => {
        onChange("I agree with that one.");
        onTranscriptReady?.("I agree with that one.");
      }}
    >
      record {questionKey}
    </button>
  ),
}));

/** Guarda as respostas em estado, como o módulo verdadeiro faz. */
const Harness: React.FC<{
  kind: "cards" | "illustrated";
}> = ({ kind }) => {
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const onSelect = (key: string, value: string) =>
    setAnswers((prev) => ({ ...prev, [key]: value }));

  const content =
    kind === "cards"
      ? {
          topic: "Choosing a club",
          prompt_cards: [
            { key: "a", title: "Which club?", bullets: ["cost", "time"], followup_questions: [] },
          ],
          discussion_questions: ["Do you prefer team sports?", "Why?"],
        }
      : {
          topic: "Planning a trip",
          situation: "Decide together where to go.",
          image: "trip.png",
          discussion_questions: ["Do you prefer team sports?", "Why?"],
        };

  const exercise = { exercise_number: 3, content } as unknown as ExamExercise;

  return kind === "cards" ? (
    <CollaborativeTask
      exercise={exercise}
      answers={answers}
      onSelect={onSelect}
      sessionId={7}
    />
  ) : (
    <IllustratedCollaborativeTask
      exercise={exercise}
      answers={answers}
      onSelect={onSelect}
      sessionId={7}
    />
  );
};

/** Leva o exercício da primeira secção para a discussão final. */
const goToDiscussion = () => {
  fireEvent.click(screen.getByText(/record 3-/));
  fireEvent.click(screen.getByText(/Move to discussion/));
};

beforeEach(() => {
  mockFetch.mockReset();
  mockFetch.mockResolvedValue({ ok: true, json: async () => ({ reply: "Go on." }) });
});

afterEach(cleanup);

describe.each([
  ["CollaborativeTask", "cards" as const],
  ["IllustratedCollaborativeTask", "illustrated" as const],
])("%s — o fecho da última secção", (_name, kind) => {
  it("does not offer to finish while there is still a section to advance to", () => {
    render(<Harness kind={kind} />);

    expect(screen.getByText(/Move to discussion/)).toBeInTheDocument();
    expect(screen.queryByText(/Finish this part/)).not.toBeInTheDocument();
  });

  it("offers to finish the part on the last section, once there is an answer", () => {
    render(<Harness kind={kind} />);
    goToDiscussion();

    // Sem resposta nenhuma na discussão não há nada a fechar.
    expect(screen.getByText(/Finish this part/)).toBeDisabled();

    fireEvent.click(screen.getByTestId("record-3-discussion-1"));

    expect(screen.getByText(/Finish this part/)).toBeEnabled();
  });

  it("closes the part with the interlocutor's closing line", () => {
    render(<Harness kind={kind} />);
    goToDiscussion();
    fireEvent.click(screen.getByTestId("record-3-discussion-1"));

    expect(
      screen.queryByText(/That's the end of this part/),
    ).not.toBeInTheDocument();

    fireEvent.click(screen.getByText(/Finish this part/));

    // A frase fica, e o botão sai: a parte está fechada.
    expect(screen.getByText(/That's the end of this part/)).toBeInTheDocument();
    expect(screen.queryByText(/Finish this part/)).not.toBeInTheDocument();
  });
});
