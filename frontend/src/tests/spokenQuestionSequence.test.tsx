/**
 * src/tests/spokenQuestionSequence.test.tsx
 *
 * A sequência de perguntas faladas do Speaking
 * (components/chat/assessment/shared/ui/SpokenQuestionSequence.tsx), partilhada
 * pelo exame e pelo Progress Check.
 *
 * O que estes testes prendem:
 *
 *  - a transcrição **não avança sozinha**: fica no ecrã, com a mesma pergunta,
 *    até o aluno confirmar. Antes, chegada a transcrição, a pergunta mudava e a
 *    caixa passava a mostrar a resposta da pergunta nova, que está vazia;
 *  - **gravar outra vez substitui a resposta** antes de confirmar, que é o que
 *    o campo de voz sempre prometeu e não dava para fazer;
 *  - a **última pergunta fecha a parte** e corre `onComplete`. Antes, a função
 *    que avançava saía logo na última e o aluno ficava no ecrã sem nada que lhe
 *    dissesse que tinha acabado;
 *  - a conversa até agora fica à vista, pergunta e resposta;
 *  - o **relógio da parte é um guia**: esgotado, avisa e não tira o microfone.
 *
 * O jsdom não tem MediaRecorder: o campo de voz é substituído por um botão que
 * devolve a transcrição seguinte da fila, como em practiceBank.test.tsx.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React, { useState } from "react";
import { SpokenQuestionSequence } from "../components/chat/assessment/shared/ui/SpokenQuestionSequence";

/** Pedidos autenticados. Criado com `vi.hoisted` para existir antes dos `vi.mock`. */
const { mockFetch, transcripts } = vi.hoisted(() => ({
  mockFetch: vi.fn(),
  transcripts: { queue: [] as string[] },
}));

vi.mock("../hooks/auth/useAuthFetch", () => ({ useAuthFetch: () => mockFetch }));

vi.mock("../components/chat/assessment/shared/ui/SpeechToTextField", () => ({
  SpeechToTextField: ({
    value,
    onChange,
    onTranscriptReady,
    disabled,
  }: {
    value: string;
    onChange: (val: string) => void;
    onTranscriptReady?: (transcript: string) => void;
    disabled?: boolean;
  }) => (
    <div>
      <span data-testid="transcript">{value}</span>
      <button
        type="button"
        disabled={disabled}
        onClick={() => {
          const next = transcripts.queue.shift() ?? "I think so.";
          onChange(next);
          onTranscriptReady?.(next);
        }}
      >
        record
      </button>
    </div>
  ),
}));

/**
 * Monta a sequência com as respostas em estado, como o exercício verdadeiro
 * faz: sem isso o `value` do campo nunca mudava e o teste provava o mock.
 */
const Harness: React.FC<{
  questions: string[];
  onComplete?: () => void;
  transitionEndpoint?: string;
  durationSeconds?: number;
}> = ({ questions, onComplete, transitionEndpoint, durationSeconds = 120 }) => {
  const [answers, setAnswers] = useState<Record<string, string>>({});
  return (
    <SpokenQuestionSequence
      questions={questions}
      questionKey={(index) => `1-${index + 1}`}
      answers={answers}
      onSelect={(key, value) => setAnswers((prev) => ({ ...prev, [key]: value }))}
      sessionId={7}
      durationSeconds={durationSeconds}
      resetKey={1}
      transitionEndpoint={transitionEndpoint}
      onComplete={onComplete}
    />
  );
};

beforeEach(() => {
  transcripts.queue = [];
  mockFetch.mockReset();
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

describe("SpokenQuestionSequence", () => {
  it("keeps the transcript and the question on screen until the student confirms", async () => {
    transcripts.queue = ["My name is Ana."];
    render(<Harness questions={["What's your name?", "Where are you from?"]} />);

    fireEvent.click(screen.getByText("record"));
    // A espera é a parte que prova. Um avanço automático não é síncrono: o
    // `handleContinue` agenda a mudança de pergunta com um `setTimeout`, e
    // olhar para o ecrã logo a seguir ao clique não distingue uma sequência
    // que ficou parada de uma que já arrancou o avanço. Esta volta deixa o
    // temporizador correr primeiro.
    await act(async () => {
      await new Promise((resolve) => window.setTimeout(resolve, 0));
    });

    // A pergunta é a mesma e a transcrição está à vista: nada avançou.
    expect(screen.getByText("What's your name?")).toBeInTheDocument();
    expect(screen.queryByText("Where are you from?")).not.toBeInTheDocument();
    expect(screen.getByTestId("transcript")).toHaveTextContent("My name is Ana.");
  });

  it("only offers the next question once there is a transcript", () => {
    render(<Harness questions={["What's your name?", "Where are you from?"]} />);

    expect(screen.queryByText(/Next question/)).not.toBeInTheDocument();

    fireEvent.click(screen.getByText("record"));

    expect(screen.getByText(/Next question/)).toBeInTheDocument();
  });

  it("lets the student record again to replace the answer before confirming", () => {
    transcripts.queue = ["My name is Ana.", "Sorry — my name is Ana Melo."];
    render(<Harness questions={["What's your name?", "Where are you from?"]} />);

    fireEvent.click(screen.getByText("record"));
    fireEvent.click(screen.getByText("record"));

    expect(screen.getByTestId("transcript")).toHaveTextContent("Sorry — my name is Ana Melo.");
    expect(screen.getByText("What's your name?")).toBeInTheDocument();
  });

  it("moves to the next question only when the student confirms", async () => {
    transcripts.queue = ["My name is Ana."];
    render(<Harness questions={["What's your name?", "Where are you from?"]} />);

    fireEvent.click(screen.getByText("record"));
    fireEvent.click(screen.getByText(/Next question/));

    await waitFor(() =>
      expect(screen.getByText("Where are you from?")).toBeInTheDocument(),
    );
    // A caixa da pergunta nova está vazia: a resposta anterior não a segue.
    expect(screen.getByTestId("transcript").textContent).toBe("");
  });

  it("keeps the conversation so far on screen, question and answer", async () => {
    transcripts.queue = ["My name is Ana."];
    render(<Harness questions={["What's your name?", "Where are you from?"]} />);

    fireEvent.click(screen.getByText("record"));
    fireEvent.click(screen.getByText(/Next question/));

    await waitFor(() =>
      expect(screen.getByText("Where are you from?")).toBeInTheDocument(),
    );
    expect(screen.getByText("What's your name?")).toBeInTheDocument();
    expect(screen.getByText("My name is Ana.")).toBeInTheDocument();
    expect(screen.getByText("AngloBot")).toBeInTheDocument();
  });

  it("closes the part on the last question and calls onComplete", () => {
    transcripts.queue = ["I'm from Coimbra."];
    const onComplete = vi.fn();
    render(<Harness questions={["Where are you from?"]} onComplete={onComplete} />);

    fireEvent.click(screen.getByText("record"));
    // Na última pergunta o botão fecha a parte em vez de pedir a seguinte.
    expect(screen.queryByText(/Next question/)).not.toBeInTheDocument();
    fireEvent.click(screen.getByText(/Finish this part/));

    expect(onComplete).toHaveBeenCalledTimes(1);
    expect(screen.getByText(/That's the end of this part/)).toBeInTheDocument();
    // Fechada a parte, não há microfone nem pergunta.
    expect(screen.queryByText("record")).not.toBeInTheDocument();
  });

  it("warns when the part's guide time runs out, without taking the microphone away", async () => {
    vi.useFakeTimers();
    render(<Harness questions={["What's your name?", "Where are you from?"]} durationSeconds={2} />);

    // Duas voltas, e não uma. O ExerciseTimer agenda o `onExpire` com um
    // setTimeout de dentro do actualizador passado ao setState, e o React só
    // corre esse actualizador na renderização seguinte: o setTimeout nasce
    // depois de este avanço acabar. A segunda volta é a que o esgota.
    await act(async () => {
      vi.advanceTimersByTime(3000);
    });
    await act(async () => {
      vi.advanceTimersByTime(1000);
    });

    expect(
      screen.getByText(/carry on while the module clock is running/),
    ).toBeInTheDocument();
    // O que o relógio da parte NÃO faz: tirar o microfone ao candidato.
    expect(screen.getByText("record")).not.toBeDisabled();
  });

  it("asks the interlocutor for the phrase between questions when there is an endpoint", async () => {
    transcripts.queue = ["My name is Ana."];
    mockFetch.mockResolvedValue({
      ok: true,
      json: async () => ({ phrase: "Thank you. And now," }),
    });
    render(
      <Harness
        questions={["What's your name?", "Where are you from?"]}
        transitionEndpoint="/api/exam/speaking/transition/"
      />,
    );

    fireEvent.click(screen.getByText("record"));
    fireEvent.click(screen.getByText(/Next question/));

    await waitFor(() =>
      expect(screen.getByText("Thank you. And now,")).toBeInTheDocument(),
    );
    expect(mockFetch).toHaveBeenCalledWith("/api/exam/speaking/transition/", {
      method: "POST",
    });
  });
});
