/**
 * src/tests/practiceBank.test.tsx
 *
 * Testes dos exercícios do banco do Practice: funções puras de
 * lib/practiceBank.ts e o fluxo do PracticeExerciseBlock (1.ª correcção com
 * pontuação e só as perguntas erradas editáveis, perguntas em diálogo, nova tentativa com as
 * respostas certas, caixa de palavras, letras trocadas, leitor do listening com 2 reproduções
 * antes do fim e sem limite depois, com a transcrição) e a aula de exercícios
 * no ChatInterface (abertura do bot, caixa de mensagem presa ao exercício,
 * fecho depois da correcção final, modal de conclusão de volta à lista,
 * mensagem não respondida de volta à caixa) e o que reproduz a apresentação
 * do livro (itálico e negrito, balões de fala, letras na lacuna, mini-diálogos
 * numerados, conversa com os falantes só no fim, carta com e sem números,
 * fichas com os ícones, parte de caixa de um listening).
 */

import { beforeEach, describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import React from "react";
import {
  countSentences,
  countWords,
  formatSeconds,
  gapDisplayForm,
  insertWord,
  isEditable,
  joinLetters,
  joinWordOrder,
  missingAnswers,
  splitBaseGaps,
  splitGaps,
  startsSentence,
  type BankExercise,
  type GradeResult,
} from "../lib/practiceBank";
import { plainText } from "../components/chat/assessment/utils/markdown";
import {
  LESSON_HISTORY_ENTRIES,
  LESSON_TEXT_MAX,
  fallbackOpening,
  lessonHistory,
  validLessonScore,
} from "../lib/practiceLesson";

/** Pedidos autenticados. Criado com `vi.hoisted` para existir antes dos `vi.mock`. */
const { mockFetch } = vi.hoisted(() => ({ mockFetch: vi.fn() }));

vi.mock("../hooks/auth/useAuthFetch", () => ({ useAuthFetch: () => mockFetch }));

// O jsdom não tem MediaRecorder: o campo de voz é substituído por um botão que
// devolve uma transcrição, para testar o fluxo da parte oral.
vi.mock("../components/chat/assessment/shared/ui/SpeechToTextField", () => ({
  SpeechToTextField: ({
    onTranscriptReady,
    onRecorded,
  }: {
    onTranscriptReady?: (transcript: string) => void;
    onRecorded?: (audio: Blob, extension: string) => void;
  }) => (
    <button
      type="button"
      onClick={() => {
        onRecorded?.(new Blob(["audio"]), "webm");
        onTranscriptReady?.("Sorry, can't talk just now. Got to go.");
      }}
    >
      record
    </button>
  ),
}));

/** Resposta bem-sucedida com os dados dados. */
const reply = (data: unknown) => Promise.resolve({ ok: true, json: () => Promise.resolve(data) });

/**
 * Repõe o mock entre testes. Com corpo entre chaves e sem valor de retorno: o
 * vitest chama o que um beforeEach devolve como função de limpeza no fim do
 * teste, e mockReset() devolve o próprio mock.
 */
const resetFetch = () => {
  mockFetch.mockReset();
};

/** Correcção de partida, a que cada teste troca só os campos que lhe interessam. */
const grade = (partial: Partial<GradeResult>): GradeResult => ({
  exercise_id: 1,
  attempt: "first",
  results: [],
  correct_count: 0,
  total: 2,
  all_correct: false,
  final: false,
  glosses: null,
  transcript: null,
  item_verbs: null,
  ...partial,
});

/* ─── Funções puras ───────────────────────────────────────────────────────── */

describe("practiceBank helpers", () => {
  it("counts words as the backend does, accented letters included", () => {
    // Os mesmos casos de tests/services/test_practice_writing_feedback.py.
    expect(countWords("I don't like it.")).toBe(4);
    expect(countWords("We met at a café near the station.")).toBe(8);
    expect(countWords("She's so naïve about her résumé.")).toBe(6);
    expect(countWords("I spent 20 minutes – maybe 25 – texting.")).toBe(7);
    expect(countWords("My well-known friend José arrived.")).toBe(5);
    expect(countWords("")).toBe(0);
  });

  it("splits gaps and joins word order answers", () => {
    expect(splitGaps("I [[1]] a [[2]].")).toEqual(["I ", 1, " a ", 2, "."]);
    expect(joinWordOrder(["you", "Sarah's friend", "are"], "?")).toBe("You Sarah's friend are?");
    expect(joinWordOrder([], "?")).toBe("");
    expect(joinLetters(["u", "t", "e", "h", "k"], [1, 3, 2, 0, 4])).toBe("theuk");
    expect(joinLetters(["a", "b"], [])).toBe("");
    // Com a forma da resposta, a palavra sai com a maiúscula e o espaço
    // ("theuk" aparecia colado dentro da frase).
    expect(joinLetters(["u", "t", "e", "h", "k"], [1, 3, 2, 0, 4], "aaa AA")).toBe("the UK");
    expect(joinLetters(["t", "i", "l", "y", "a"], [1, 0, 4, 2, 3], "Aaaaa")).toBe("Italy");
    // A meio da palavra, ou com letras a mais, fica o que o aluno escolheu.
    expect(joinLetters(["u", "t", "e", "h", "k"], [1, 3], "aaa AA")).toBe("th");
  });

  it("inserts the word at the start, in the middle and before the final punctuation", () => {
    expect(insertWord("I enjoy watching films.", "particularly", 1)).toBe("I particularly enjoy watching films.");
    expect(insertWord("I enjoy films.", "really", 0)).toBe("really I enjoy films.");
    expect(insertWord("I enjoy films.", "really", 3)).toBe("I enjoy films really.");
  });

  it("finds missing answers and which items stay editable", () => {
    const questions = [{ number: 1 }, { number: 2 }];
    expect(missingAnswers(questions, { "1": "A", "2": " " })).toEqual([2]);
    const first = grade({
      results: [
        { number: 1, correct: false, given: "A", retry_allowed: true, correct_answer: null, clue: "c" },
        { number: 2, correct: true, given: "B", retry_allowed: false, correct_answer: "B", clue: null },
      ],
    });
    expect(isEditable(1, null)).toBe(true);
    expect(isEditable(1, first)).toBe(true);
    expect(isEditable(2, first)).toBe(false);
    expect(isEditable(1, { ...first, final: true })).toBe(false);
  });
});

/* ─── PracticeExerciseBlock ───────────────────────────────────────────────── */

/** Exercício de escolha múltipla com duas lacunas, usado na maior parte dos testes. */
const choiceExercise: BankExercise = {
  id: 1,
  unit_code: "B1_U1",
  level: "B1",
  skill: "grammar",
  exercise_type: "gap_multiple_choice",
  media_folder: "my_grammar/B1/uk/unit_1",
  content: {
    topic: "Present simple",
    instructions: "Select the verb form that completes each sentence.",
    questions: [
      { number: 1, stem: "We usually [[1]] to the café.", options: { A: "are going", B: "goes", C: "go" } },
      { number: 2, stem: "I [[2]] a book now.", options: { A: "read", B: "'m reading", C: "reading" } },
    ],
  },
};

describe("PracticeExerciseBlock", () => {
  beforeEach(resetFetch);

  it("checks, shows the score, lets the student fix only the wrong item and then reveals the answer", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const onNext = vi.fn();
    mockFetch
      .mockImplementationOnce(() =>
        reply(grade({
          correct_count: 1,
          results: [
            { number: 1, correct: false, given: "A", retry_allowed: true, correct_answer: null, clue: "usually = routine" },
            { number: 2, correct: true, given: "B", retry_allowed: false, correct_answer: "B", clue: null },
          ],
        })),
      )
      .mockImplementationOnce(() =>
        reply(grade({
          attempt: "retry",
          final: true,
          correct_count: 2,
          all_correct: true,
          results: [
            { number: 1, correct: true, given: "C", retry_allowed: false, correct_answer: "C", clue: "usually = routine" },
            { number: 2, correct: true, given: "B", retry_allowed: false, correct_answer: "B", clue: null },
          ],
        })),
      );

    const onFinished = vi.fn();
    render(<PracticeExerciseBlock exercise={choiceExercise} variant="UK" onNext={onNext} onBack={() => {}} onFinished={onFinished} />);

    const check = screen.getByRole("button", { name: "Check answers" });
    expect(check).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: /are going/ }));
    fireEvent.click(screen.getByRole("button", { name: /'m reading/ }));
    expect(check).not.toBeDisabled();
    fireEvent.click(check);

    await screen.findByText("1 out of 2 correct");
    expect(mockFetch).toHaveBeenCalledWith("/api/practice/bank/answer/", expect.objectContaining({
      method: "POST",
      json: { exercise_id: 1, answers: { "1": "A", "2": "B" }, variant: "UK", attempt: "first" },
    }));
    expect(screen.getByText("usually = routine")).toBeInTheDocument();
    expect(screen.queryByText(/Correct answer/)).toBeNull();
    expect(screen.getByRole("button", { name: /'m reading/ })).toBeDisabled();
    expect(onFinished).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: /^C go$/ }));
    fireEvent.click(screen.getByRole("button", { name: "Check again" }));

    await waitFor(() => expect(onFinished).toHaveBeenCalledTimes(1));
    expect(mockFetch.mock.calls[1][1].json.attempt).toBe("retry");
    expect(screen.getByText("1 out of 2 correct")).toBeInTheDocument();
    // A correcção ficou final: avisa uma vez, com a pontuação da 1.ª correcção e
    // com o juízo por área dessa correcção — aqui null, porque o servidor não o
    // mandou.
    expect(onFinished).toHaveBeenCalledWith({ correct: 1, total: 2 }, null);
    // Corrigido, o rodapé fica sem botões: o exercício acaba em si mesmo, e é o
    // modal de conclusão que leva o aluno de volta à lista.
    expect(screen.queryByRole("button", { name: "Next exercise" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Back" })).toBeNull();
    expect(screen.queryByRole("button", { name: /^Check/ })).toBeNull();
    expect(onNext).not.toHaveBeenCalled();
  });

  it("shows a short dialogue item speaker by speaker, with the chosen option in the gap", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      content: {
        topic: "be: I / you / we",
        instructions: "Select the words that complete each sentence.",
        questions: [
          {
            number: 1,
            dialogue: [
              { speaker: "A", text: "Are you OK?" },
              { speaker: "B", text: "No, [[1]]." },
            ],
            options: { A: "I not am", B: "I'm not" },
          },
        ],
      },
    };
    render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);

    expect(screen.getByText("Are you OK?")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /I'm not/ }));
    // A opção escolhida aparece dentro da fala de B, não numa frase à parte.
    const filled = screen.getAllByText("I'm not").find((node) => node.tagName === "SPAN" && node.closest("p")?.textContent?.startsWith("B"));
    expect(Boolean(filled)).toBe(true);
    expect(filled?.closest("p")?.textContent).toBe("BNo, I'm not.");
  });

  it("fills a gap from the word box and crosses the word out", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      exercise_type: "gap_word_box",
      content: {
        topic: "Greeting people",
        instructions: "Select a gap, then select the word from the box.",
        box: ["nice", "news", "must"],
        example: { stem: "Oh, how [[0]]!", answer: "nice" },
        questions: [
          { number: 1, stem: "That's fantastic [[1]]!" },
          { number: 2, stem: "We really [[2]] go." },
        ],
      },
    };
    render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);

    fireEvent.click(screen.getByRole("button", { name: "Gap 1" }));
    fireEvent.click(screen.getByRole("button", { name: "news" }));
    expect(screen.getByRole("button", { name: "Gap 1: news" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "news" })).toHaveClass("line-through");
    expect(screen.getByRole("button", { name: "nice" })).toBeDisabled();
    expect(screen.getByText("1 left to answer")).toBeInTheDocument();
  });

  it("spells a word from the scrambled letters, waits for all of them and shows the key's form when right", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "vocabulary",
      exercise_type: "letter_order",
      content: {
        topic: "Countries",
        instructions: "Select the letters in the correct order to spell the country that completes each sentence.",
        example: { stem: "Rio de Janeiro is in [[0]].", letters: ["r", "a", "b", "i", "l", "z"], answer: "Brazil" },
        questions: [{ number: 1, stem: "London is in [[1]].", letters: ["u", "t", "e", "h", "k"], shape: "aaa AA" }],
      },
    };
    mockFetch.mockImplementationOnce(() =>
      reply(grade({
        total: 1,
        correct_count: 1,
        all_correct: true,
        final: true,
        results: [{ number: 1, correct: true, given: "theuk", retry_allowed: false, correct_answer: "the UK", clue: null }],
      })),
    );
    render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);

    // O exemplo vem resolvido, com as letras do livro.
    expect(screen.getByText("Brazil")).toBeInTheDocument();
    const check = screen.getByRole("button", { name: "Check answers" });
    for (const letter of ["t", "h", "e"]) fireEvent.click(screen.getByRole("button", { name: `Add the letter “${letter}”` }));
    // Uma palavra a meio não conta como resposta.
    expect(check).toBeDisabled();
    expect(screen.getByText("the")).toBeInTheDocument();

    // Tirar uma letra devolve-a aos botões; limpar devolve todas.
    fireEvent.click(screen.getByRole("button", { name: "Remove the letter “e”" }));
    expect(screen.getByRole("button", { name: "Add the letter “e”" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Clear" }));
    expect(screen.getAllByRole("button", { name: /^Add the letter/ })).toHaveLength(5);

    for (const letter of ["t", "h", "e", "u", "k"]) fireEvent.click(screen.getByRole("button", { name: `Add the letter “${letter}”` }));
    expect(check).not.toBeDisabled();
    // Já com as cinco letras, a frase lê-se "the UK", não "theuk".
    expect(screen.getByText("the UK")).toBeInTheDocument();
    fireEvent.click(check);

    await screen.findByText("1 out of 1 correct");
    expect(mockFetch.mock.calls[0][1].json.answers).toEqual({ "1": "the UK" });
    // Certa, a lacuna mostra a forma da chave e as letras ficam bloqueadas.
    expect(screen.getByText("the UK")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Remove the letter “k”" })).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Clear" })).toBeNull();
  });

  it("shows a word box item with two gaps as one card, each gap answered and corrected on its own", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      exercise_type: "gap_word_box",
      content: {
        topic: "be: he / she / they",
        instructions: "Select a gap, then select the words from the box that complete it.",
        box: ["are", "they aren't"],
        questions: [
          { number: 1, dialogue: [{ speaker: "A", text: "[[1]] they Italian?" }, { speaker: "B", text: "No, [[2]]. They're Spanish." }] },
          { number: 2, part_of: 1 },
        ],
      },
    };
    mockFetch.mockImplementationOnce(() =>
      reply(grade({
        correct_count: 1,
        results: [
          { number: 1, correct: true, given: "are", retry_allowed: false, correct_answer: "are", clue: null },
          { number: 2, correct: false, given: "", retry_allowed: true, correct_answer: null, clue: "Negative short answer." },
        ],
      })),
    );
    render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);

    // Um número à frente da frase, e um só — nunca um intervalo. Com duas
    // lacunas na mesma frase, cada uma leva também o seu número ao lado, que é
    // o que as distingue sem o intervalo.
    expect(screen.getByText("1.")).toBeInTheDocument();
    expect(screen.queryByText("1–2.")).toBeNull();
    expect(
      [...document.querySelectorAll(".gap-number")].map((span) => span.textContent),
    ).toEqual(["1", "2"]);
    fireEvent.click(screen.getByRole("button", { name: "Gap 1" }));
    fireEvent.click(screen.getByRole("button", { name: "are" }));
    fireEvent.click(screen.getByRole("button", { name: "Gap 2" }));
    fireEvent.click(screen.getByRole("button", { name: "they aren't" }));
    fireEvent.click(screen.getByRole("button", { name: "Check answers" }));

    await screen.findByText("1 out of 2 correct");
    expect(mockFetch.mock.calls[0][1].json.answers).toEqual({ "1": "are", "2": "they aren't" });
    expect(screen.getByText("Negative short answer.")).toBeInTheDocument();
  });

  it("starts each sentence to correct in its box, sends it as written and can put the given sentence back", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "writing",
      exercise_type: "sentence_correction",
      content: {
        topic: "Capital letters and full stops",
        instructions: "Correct each sentence: add capital letters and full stops where they are missing.",
        example: { sentence: "He's a student He's in your class.", answer: "He's a student. He's in your class." },
        questions: [
          { number: 1, sentence: "This is diana" },
          { number: 2, sentence: "I'm from Mexico." },
        ],
      },
    };
    mockFetch.mockImplementationOnce(() =>
      reply(grade({
        correct_count: 2,
        all_correct: true,
        final: true,
        results: [
          { number: 1, correct: true, given: "This is Diana.", retry_allowed: false, correct_answer: "This is Diana.", clue: null },
          { number: 2, correct: true, given: "I'm from Mexico.", retry_allowed: false, correct_answer: "I'm from Mexico.", clue: null },
        ],
      })),
    );
    render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);

    const first = screen.getByRole("textbox", { name: "Answer for question 1" });
    expect(first).toHaveValue("This is diana");
    // A frase certa pode ir tal como está: nada falta responder.
    const check = screen.getByRole("button", { name: "Check answers" });
    expect(check).not.toBeDisabled();

    fireEvent.change(first, { target: { value: "This is Dia" } });
    fireEvent.click(screen.getByRole("button", { name: "Start again" }));
    expect(first).toHaveValue("This is diana");
    expect(screen.queryByRole("button", { name: "Start again" })).toBeNull();

    fireEvent.change(first, { target: { value: "This is Diana." } });
    fireEvent.click(check);
    await screen.findByText("2 out of 2 correct");
    expect(mockFetch.mock.calls[0][1].json.answers).toEqual({ "1": "This is Diana.", "2": "I'm from Mexico." });
    expect(first).toBeDisabled();
  });

  it("keeps the verb box shut until a gap is active, shows the chosen verb and the right one at the end", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      exercise_type: "gap_verb_box",
      content: {
        topic: "Review of tenses",
        instructions: "Select a sentence, then select its verb from the box and type the correct form.",
        box: ["meet", "work"],
        example: { stem: "John [[0]] in a small marketing agency.", answer: "is working", box_verb: "work" },
        items: [{ number: 1, gaps: [1, 2], stem: "[[1]] you ever [[2]] anybody famous?" }],
        questions: [{ number: 1 }, { number: 2 }],
      },
    };
    mockFetch.mockImplementationOnce(() =>
      reply(grade({
        total: 2,
        final: true,
        correct_count: 2,
        all_correct: true,
        results: [
          { number: 1, correct: true, given: "Have", retry_allowed: false, correct_answer: "Have", clue: null },
          { number: 2, correct: true, given: "met", retry_allowed: false, correct_answer: "met", clue: null },
        ],
        item_verbs: { "1": "meet" },
      })),
    );
    render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);

    // o verbo do exemplo já está riscado; os outros só abrem com uma lacuna activa
    expect(screen.getByRole("button", { name: "work" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "work" })).toHaveClass("line-through");
    expect(screen.getByRole("button", { name: "meet" })).toBeDisabled();

    const gaps = screen.getAllByRole("textbox");
    expect(gaps).toHaveLength(2);
    fireEvent.focus(gaps[0]);
    fireEvent.click(screen.getByRole("button", { name: "meet" }));
    expect(screen.getByText("(meet)")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "meet" })).toHaveClass("line-through");

    fireEvent.change(gaps[0], { target: { value: "Have" } });
    fireEvent.change(gaps[1], { target: { value: "met" } });
    fireEvent.click(screen.getByRole("button", { name: "Check answers" }));

    // no fim, o verbo de cada item vem do backend
    await screen.findByText("Verb: meet");
    expect(screen.getByText("2 out of 2 correct")).toBeInTheDocument();
  });

  it("runs the spoken part by phases and shows the summary the server counted", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "speaking",
      exercise_type: "spoken_roleplay",
      content: {
        topic: "Breaking off a conversation",
        instructions: "Listen to the model, then have the conversation out loud.",
        situation: "You are on the phone with a colleague who keeps talking.",
        role_bot: "The colleague, happy to carry on chatting.",
        role_student: "You. Break off the call politely.",
        targets: ["Can't talk just now", "Got to go", "Must be off"],
        model: [
          { speaker: "CALLER", text: "Sorry, but I really must go now." },
          { speaker: "FRIEND", text: "Speak to you soon." },
        ],
        phases: [
          { number: 1, task: "Say you cannot talk now.", targets: ["Can't talk just now"] },
          { number: 2, task: "Break off the call.", targets: ["Got to go"] },
        ],
        questions: [],
      },
    };
    const turns = [
      { exercise_id: 1, reply: "Oh, come on, one more minute!", phase: 1, next_phase: 2, said: ["Can't talk just now"], model_failed: false },
      { exercise_id: 1, reply: "All right, bye!", phase: 2, next_phase: null, said: ["Got to go"], model_failed: false },
    ];
    let turn = 0;
    mockFetch.mockImplementation((url: string) => {
      if (url.includes("/recordings/save/")) return reply({ id: 40 + turn, duration: 5 });
      if (url.includes("/speaking/finish/")) {
        return reply({
          exercise_id: 1, attempt: "first", phases_done: 2, phases_total: 2,
          said: ["Can't talk just now", "Got to go"], missing: ["Must be off"], by_phase: {}, clear: true,
        });
      }
      return reply(turns[turn++]);
    });
    render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);

    expect(screen.getByText("You are on the phone with a colleague who keeps talking.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Play the model/ })).toBeInTheDocument();
    expect(screen.getByText(/Phase 1 of 2/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "record" }));
    await screen.findByText("Oh, come on, one more minute!");
    expect(screen.getByText(/Phase 2 of 2/)).toBeInTheDocument();
    // a gravação é guardada antes do turno, por isso o turno procura-se pelo
    // endereço e não pela ordem das chamadas
    const firstTurn = mockFetch.mock.calls.find((call) => String(call[0]).includes("/speaking/turn/"));
    expect(firstTurn?.[1].json).toEqual({
      exercise_id: 1, variant: "UK", phase: 1,
      transcript: "Sorry, can't talk just now. Got to go.", history: [],
    });

    fireEvent.click(screen.getByRole("button", { name: "record" }));
    await screen.findByText("You used 2 of the 3 phrases");
    expect(screen.getByText("2 of 2 phases completed")).toBeInTheDocument();
    // as gravações guardadas vão no fecho, para o servidor decidir a inteligibilidade
    const finish = mockFetch.mock.calls.find((call) => String(call[0]).includes("/speaking/finish/"));
    expect(finish?.[1].json.recording_ids).toEqual([40, 41]);
    expect(screen.getByRole("button", { name: /Do it again/ })).toBeInTheDocument();
  });

  it("orders the excerpts, blocks a position used elsewhere and shows the explanation in order at the end", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "speaking",
      exercise_type: "excerpt_order",
      content: {
        topic: "Explaining and checking understanding",
        instructions: "Put the excerpts in the correct order.",
        excerpts: [
          { number: 1, text: "Always remember to keep still." },
          { number: 2, text: "Is that clear?" },
          { number: 3, text: "You don't need an expensive camera." },
        ],
        given: { number: 3, position: 1 },
        questions: [{ number: 1 }, { number: 2 }],
      },
    };
    mockFetch
      .mockImplementationOnce(() =>
        reply(grade({
          correct_count: 0,
          results: [
            { number: 1, correct: false, given: "3", retry_allowed: true, correct_answer: null, clue: "It is one more tip." },
            { number: 2, correct: false, given: "2", retry_allowed: true, correct_answer: null, clue: "It closes the explanation." },
          ],
        })),
      )
      .mockImplementationOnce(() =>
        reply(grade({
          attempt: "retry", final: true, correct_count: 2, all_correct: true,
          results: [
            { number: 1, correct: true, given: "2", retry_allowed: false, correct_answer: "2", clue: "It is one more tip." },
            { number: 2, correct: true, given: "3", retry_allowed: false, correct_answer: "3", clue: "It closes the explanation." },
          ],
        })),
      );

    render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);

    // o excerto que o livro já dá numerado mostra a posição e não tem botões
    const groups = screen.getAllByRole("group");
    expect(groups).toHaveLength(3);
    expect(groups[2].querySelectorAll("button")).toHaveLength(0);
    const positionButton = (excerpt: number, position: number) =>
      groups[excerpt - 1].querySelectorAll("button")[position - 1] as HTMLButtonElement;

    // a posição do excerto dado está ocupada desde o início
    expect(positionButton(1, 1)).toBeDisabled();

    fireEvent.click(positionButton(1, 3));
    expect(positionButton(1, 3)).toHaveAttribute("aria-pressed", "true");
    // a mesma posição fica riscada e bloqueada no outro excerto
    expect(positionButton(2, 3)).toBeDisabled();
    expect(positionButton(2, 3)).toHaveClass("line-through");

    fireEvent.click(positionButton(2, 2));
    fireEvent.click(screen.getByRole("button", { name: "Check answers" }));

    await screen.findByText("0 out of 2 correct");
    expect(mockFetch).toHaveBeenCalledWith("/api/practice/bank/answer/", expect.objectContaining({
      json: { exercise_id: 1, answers: { "1": "3", "2": "2" }, variant: "UK", attempt: "first" },
    }));
    expect(screen.getByText("It closes the explanation.")).toBeInTheDocument();
    // a explicação pela ordem certa só aparece quando nada fica por tentar
    expect(screen.queryByText(/The explanation in the right order/)).toBeNull();
    expect(document.querySelector("ol")).toBeNull();

    fireEvent.click(positionButton(1, 2));
    fireEvent.click(positionButton(2, 3));
    fireEvent.click(screen.getByRole("button", { name: "Check again" }));

    await screen.findByText(/The explanation in the right order/);
    const ordered = document.querySelectorAll("ol li");
    expect([...ordered].map((item) => item.textContent)).toEqual([
      "You don't need an expensive camera.",
      "Always remember to keep still.",
      "Is that clear?",
    ]);
    // a pontuação mostrada continua a da 1.ª correcção, que é a registada
    expect(screen.getByText("0 out of 2 correct")).toBeInTheDocument();
  });

  it("shows a matching part as a grid: endings once and letter buttons per item", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    // O exercício é um listening: o leitor de áudio pára ao desmontar, e o jsdom não tem pause().
    vi.spyOn(HTMLMediaElement.prototype, "pause").mockImplementation(() => {});
    const endings = { A: "goes to a club every week.", B: "is friends with the people he lives with.", C: "meets people in a café every week." };
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "listening",
      exercise_type: "listening_multiple_choice",
      content: {
        topic: "Making friends",
        instructions: "Play the podcast, then answer the questions.",
        audio: { file: "listening_01.mp3", plays_allowed: 2 },
        parts: [{ instructions: "Select the ending that makes each sentence true.", example: { stem: "Sophia …", options: endings, answer: "C" } }],
        questions: [
          { number: 1, part: 0, stem: "Ollie …", options: endings },
          { number: 2, part: 0, stem: "Ethan …", options: endings },
        ],
      },
    };
    render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);

    expect(screen.getAllByText("goes to a club every week.")).toHaveLength(1);
    const rowOllie = screen.getByRole("group", { name: "Ollie …" });
    const rowEthan = screen.getByRole("group", { name: "Ethan …" });
    expect(rowOllie.querySelectorAll("button")).toHaveLength(3);
    fireEvent.click(rowOllie.querySelectorAll("button")[0]);
    expect(rowOllie.querySelector('[aria-pressed="true"]')?.textContent).toBe("A");
    expect(rowEthan.querySelector('[aria-pressed="true"]')).toBeNull();
    expect(screen.getByText("1 left to answer")).toBeInTheDocument();
  });

  it("limits listening plays before the end and shows the transcript with no limit afterwards", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    vi.spyOn(HTMLMediaElement.prototype, "play").mockResolvedValue(undefined);
    vi.spyOn(HTMLMediaElement.prototype, "pause").mockImplementation(() => {});
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "listening",
      exercise_type: "listening_multiple_choice",
      media_folder: "my_listening/B1/uk/unit_1/listening_01",
      content: {
        topic: "Making friends",
        instructions: "Play the podcast, then answer the questions.",
        audio: { file: "listening_01.mp3", plays_allowed: 2 },
        parts: [{ instructions: "Select True or False.", example: null }],
        questions: [{ number: 1, part: 0, stem: "Ollie likes parties.", options: { A: "True", B: "False" } }],
      },
    };
    mockFetch.mockImplementationOnce(() =>
      reply(grade({
        total: 1,
        final: true,
        results: [{ number: 1, correct: false, given: "A", retry_allowed: false, correct_answer: "B", clue: "I don't like parties" }],
        transcript: [{ speaker: "OLLIE", text: "I don't particularly like going to parties." }],
      })),
    );
    const { container } = render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);

    expect(container.querySelector("audio")?.getAttribute("src")).toContain("/roadmap-media/practice/my_listening/B1/uk/unit_1/listening_01/listening_01.mp3");
    expect(screen.getByText("0/2")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /True/ }));
    fireEvent.click(screen.getByRole("button", { name: "Check answers" }));

    await waitFor(() => expect(screen.getByText("No limit")).toBeInTheDocument());
    expect(screen.getByText("OLLIE")).toBeInTheDocument();
    expect(screen.getByText(/Correct answer/)).toBeInTheDocument();
    expect(screen.getByText("0 out of 1 correct")).toBeInTheDocument();
  });

  it("gives each part of a listening its own player and shows the transcript part by part at the end", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    vi.spyOn(HTMLMediaElement.prototype, "play").mockResolvedValue(undefined);
    vi.spyOn(HTMLMediaElement.prototype, "pause").mockImplementation(() => {});
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "listening",
      exercise_type: "listening_multiple_choice",
      media_folder: "my_listening/A1/uk/unit_1/listening_01",
      content: {
        topic: "Nice to meet you",
        instructions: "Listen to the three parts of the story and answer the questions.",
        audio: { file: null, plays_allowed: 2 },
        parts: [
          { instructions: "Listen to Part 1.", example: null, audio_file: "listening_01_part_1.mp3" },
          { instructions: "Listen to Part 2.", example: null, audio_file: "listening_01_part_2.mp3" },
        ],
        questions: [
          { number: 1, part: 0, stem: "Where is Sophia from?", options: { A: "the UK", B: "Canada" } },
          { number: 2, part: 1, stem: "What's the manager's name?", options: { A: "Daniel", B: "David" } },
        ],
      },
    };
    mockFetch.mockImplementationOnce(() =>
      reply(grade({
        total: 2,
        correct_count: 2,
        all_correct: true,
        final: true,
        results: [
          { number: 1, correct: true, given: "B", retry_allowed: false, correct_answer: "B", clue: null },
          { number: 2, correct: true, given: "B", retry_allowed: false, correct_answer: "B", clue: null },
        ],
        transcript: [
          { speaker: "RECEPTIONIST", text: "From Canada?", part: 0 },
          { speaker: "DAVID", text: "I'm David.", part: 1 },
        ],
      })),
    );
    const { container } = render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);

    const sources = [...container.querySelectorAll("audio")].map((audio) => audio.getAttribute("src"));
    expect(sources).toHaveLength(2);
    expect(sources[0]).toContain("/my_listening/A1/uk/unit_1/listening_01/listening_01_part_1.mp3");
    expect(sources[1]).toContain("/listening_01_part_2.mp3");
    expect(screen.getAllByText("0/2")).toHaveLength(2);

    fireEvent.click(screen.getByRole("button", { name: /Canada/ }));
    fireEvent.click(screen.getByRole("button", { name: /David/ }));
    fireEvent.click(screen.getByRole("button", { name: "Check answers" }));

    await waitFor(() => expect(screen.getAllByText("No limit")).toHaveLength(2));
    // A transcrição mostra cada parte com o seu título e as suas falas.
    const receptionist = screen.getByText("RECEPTIONIST");
    const david = screen.getByText("DAVID");
    expect(receptionist.closest("section")?.textContent).toContain("Part 1");
    expect(david.closest("section")?.textContent).toContain("Part 2");
  });
});

/* ─── Tabela (statement_choice) e reading com artigo ─────────────────────── */

describe("statement table and article reading", () => {
  beforeEach(resetFetch);

  const tipsExercise: BankExercise = {
    id: 7,
    unit_code: "B2_U1",
    level: "B2",
    skill: "writing",
    exercise_type: "statement_choice",
    media_folder: "my_writing/B2/uk/unit_1",
    content: {
      topic: "Organising an article",
      instructions: "Read the tips for writing an article. Select **Good** or **Bad** for each tip.",
      heading: "When you're writing an article …",
      options: { A: "Good", B: "Bad" },
      example: { stem: "plan the structure of your article before you start writing it.", answer: "A" },
      questions: [
        { number: 1, stem: "write the article in your own language first, then translate it.", options: { A: "Good", B: "Bad" } },
        { number: 2, stem: "include questions to engage the reader.", options: { A: "Good", B: "Bad" } },
      ],
    },
  };

  it("shows the tips as a table, one column per option, and marks each row after the check", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const onFinished = vi.fn();
    mockFetch.mockImplementation(() =>
      reply(grade({
        exercise_id: 7,
        final: true,
        correct_count: 1,
        feedback: { strong: ["Linking words"], to_work_on: ["Articles"] },
        results: [
          { number: 1, correct: false, given: "A", retry_allowed: false, correct_answer: "B", clue: "A translated article rarely sounds natural." },
          { number: 2, correct: true, given: "A", retry_allowed: false, correct_answer: "A", clue: null },
        ],
      })),
    );
    render(<PracticeExerciseBlock exercise={tipsExercise} variant="UK" onNext={() => {}} onBack={() => {}} onFinished={onFinished} />);

    expect(screen.getByRole("table")).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "When you're writing an article …" })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "Good" })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "Bad" })).toBeInTheDocument();
    expect(screen.getByText("plan the structure of your article before you start writing it.")).toBeInTheDocument();

    const check = screen.getByRole("button", { name: "Check answers" });
    expect(check).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Good: write the article in your own language first, then translate it." }));
    expect(check).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Good: include questions to engage the reader." }));
    expect(screen.getByRole("button", { name: "Good: include questions to engage the reader." })).toHaveAttribute("aria-pressed", "true");
    fireEvent.click(check);

    await screen.findByText("1 out of 2 correct");
    expect(mockFetch.mock.calls[0][1].json.answers).toEqual({ "1": "A", "2": "A" });
    expect(screen.getByText("A translated article rarely sounds natural.")).toBeInTheDocument();
    expect(screen.getByText("B. Bad")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Bad: write the article in your own language first, then translate it." })).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Next exercise" })).toBeNull();
    // A pontuação e o juízo por área da 1.ª correcção viajam juntos.
    expect(onFinished).toHaveBeenCalledWith(
      { correct: 1, total: 2 },
      { strong: ["Linking words"], to_work_on: ["Articles"] },
    );
  });

  it("shows an article with its title beside the questions, and a solved example in a part", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const articleExercise: BankExercise = {
      id: 8,
      unit_code: "B2_U1",
      level: "B2",
      skill: "reading",
      exercise_type: "reading_multiple_choice",
      media_folder: "my_reading/B2/uk/unit_1",
      content: {
        topic: "I really missed my phone all day",
        instructions: "Read the **article**, then answer the questions.",
        source: {
          type: "article",
          title: "Face-to-face texting",
          text: "A lot of people think that technology brings people closer together.\n\nOne day my husband and I decided not to speak.",
        },
        parts: [
          { instructions: "Select **True** or **False** for each sentence.", example: null },
          {
            instructions: "Select the best ending for each sentence.",
            example: { stem: "The purpose of the first paragraph is …", options: { A: "to explain the writer's motivation", B: "to compare types of communication" }, answer: "A" },
          },
        ],
        questions: [
          { number: 1, part: 0, stem: "The woman has the same opinion as most other people.", options: { A: "True", B: "False" } },
          { number: 2, part: 1, stem: "The main rule of the experiment was that they …", options: { A: "had to communicate as little as possible", B: "couldn't say anything to each other" } },
        ],
      },
    };
    render(<PracticeExerciseBlock exercise={articleExercise} variant="UK" onNext={() => {}} onBack={() => {}} />);

    expect(screen.getByRole("heading", { name: "Face-to-face texting" })).toBeInTheDocument();
    expect(screen.getByText("One day my husband and I decided not to speak.")).toBeInTheDocument();
    expect(screen.getByText("The purpose of the first paragraph is …")).toBeInTheDocument();
    expect(screen.getByText("The main rule of the experiment was that they …")).toBeInTheDocument();
    expect(screen.queryByText("From:")).toBeNull();
  });
});

/* ─── Aula de exercícios (ChatInterface, purpose "practice-bank") ────────── */

describe("practice lesson helpers", () => {
  const item = {
    opening: "Let's start.",
    messages: [
      { id: "a", text: "What does usually mean?", sender: "user" as const },
      { id: "b", text: "It means most of the time.", sender: "ai" as const },
    ],
  };

  it("builds the history of one exercise, oldest first, capped and clipped", () => {
    expect(lessonHistory(item)).toEqual([
      { role: "assistant", content: "Let's start." },
      { role: "user", content: "What does usually mean?" },
      { role: "assistant", content: "It means most of the time." },
    ]);
    const long = {
      opening: "open",
      messages: Array.from({ length: 12 }, (_, i) => ({
        id: String(i),
        text: i === 11 ? "x".repeat(LESSON_TEXT_MAX + 50) : `m${i}`,
        sender: (i % 2 ? "ai" : "user") as "ai" | "user",
      })),
    };
    const history = lessonHistory(long);
    expect(history).toHaveLength(LESSON_HISTORY_ENTRIES);
    expect(history[0].content).toBe("m4");
    expect(history[history.length - 1].content).toHaveLength(LESSON_TEXT_MAX);
  });

  it("only sends a score the serializer accepts", () => {
    expect(validLessonScore({ correct: 3, total: 5 })).toEqual({ correct: 3, total: 5 });
    expect(validLessonScore({ correct: 6, total: 5 })).toBeNull();
    expect(validLessonScore({ correct: 0, total: 0 })).toBeNull();
    expect(validLessonScore({ correct: 1.5, total: 5 })).toBeNull();
    expect(validLessonScore(null)).toBeNull();
  });

  it("falls back to a fixed opening in the learner's spelling", () => {
    expect(fallbackOpening(choiceExercise, "UK")).toBe('Let\'s practise "Present simple".');
    expect(fallbackOpening(choiceExercise, "US")).toBe('Let\'s practice "Present simple".');
  });
});

describe("practice lesson in the chat", () => {
  beforeEach(() => {
    resetFetch();
    // O jsdom não tem scroll nos elementos.
    window.HTMLElement.prototype.scrollTo = vi.fn();
    window.HTMLElement.prototype.scrollIntoView = vi.fn();
  });

  it("opens the exercise with the bot, asks before leaving it, and ends it with the completion modal", async () => {
    const { default: ChatInterface } = await import("../components/chat/ChatInterface");
    const second: BankExercise = { ...choiceExercise, id: 2, content: { ...choiceExercise.content, topic: "Question forms" } };
    mockFetch.mockImplementation((url: string, init?: { json?: Record<string, unknown> }) => {
      const body = init?.json ?? {};
      if (url === "/api/auth/me/") return reply({ active_variant: "US" });
      if (url.includes("exercise_id=1")) return reply({ exercise: choiceExercise });
      if (url.startsWith("/api/practice/bank/next/")) return reply({ exercise: second });
      if (url === "/api/practice/bank/lesson-turn/") {
        if (body.stage === "open") return reply({ reply: `Opening ${body.exercise_id}.` });
        if (body.stage === "message") return reply({ reply: `About: ${body.message}` });
        return reply({ reply: "Closing." });
      }
      if (url === "/api/practice/bank/answer/") {
        return reply(grade({
          final: true,
          correct_count: 1,
          feedback: { strong: ["Adverbs of frequency"], to_work_on: ["Question forms"] },
          results: [
            { number: 1, correct: false, given: "A", retry_allowed: false, correct_answer: "C", clue: null },
            { number: 2, correct: true, given: "B", retry_allowed: false, correct_answer: "B", clue: null },
          ],
        }));
      }
      return reply({});
    });
    const lessonCalls = () =>
      mockFetch.mock.calls
        .filter(([url]) => url === "/api/practice/bank/lesson-turn/")
        .map(([, init]) => init.json);

    render(
      <MemoryRouter initialEntries={["/practice/grammar/exercises?exerciseId=1"]}>
        <Routes>
          <Route path="/practice/:skill/exercises" element={<ChatInterface purpose="practice-bank" />} />
          <Route path="/dashboard/practice/grammar" element={<p>Grammar card</p>} />
        </Routes>
      </MemoryRouter>,
    );

    // A aula abre com o bot a cumprimentar: o exercício só é pedido depois do
    // "Let's do it!".
    await screen.findByText(/Welcome to your grammar practice/);
    expect(mockFetch.mock.calls.some(([url]) => url.startsWith("/api/practice/bank/next/"))).toBe(false);
    fireEvent.click(await screen.findByRole("button", { name: "Let's do it!" }));

    await screen.findByText("Opening 1.");
    expect(mockFetch).toHaveBeenCalledWith("/api/practice/bank/next/?skill=grammar&variant=US&exercise_id=1");
    expect(mockFetch.mock.calls.some(([url]) => url === "/api/chat/")).toBe(false);
    expect(screen.getByRole("heading", { name: "My grammar: Present simple" })).toBeInTheDocument();
    expect(lessonCalls()[0]).toMatchObject({ exercise_id: 1, variant: "US", stage: "open", history: [], score: null });

    const box = screen.getByRole("textbox");
    fireEvent.change(box, { target: { value: "What does usually mean?" } });
    fireEvent.keyDown(box, { key: "Enter" });
    await screen.findByText("About: What does usually mean?");
    expect(lessonCalls()[1]).toMatchObject({
      exercise_id: 1,
      stage: "message",
      message: "What does usually mean?",
      history: [{ role: "assistant", content: "Opening 1." }],
    });

    // Sair a meio pede confirmação, com o texto da aula; "Keep going" fica.
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    await screen.findByText("Leave these exercises?");
    expect(screen.queryByText("Grammar card")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Keep going" }));

    fireEvent.click(screen.getByRole("button", { name: /are going/ }));
    fireEvent.click(screen.getByRole("button", { name: /'m reading/ }));
    fireEvent.click(screen.getByRole("button", { name: "Check answers" }));
    await screen.findByText("Closing.");
    const closing = lessonCalls().filter((call) => call.stage === "after_check");
    expect(closing).toHaveLength(1);
    expect(closing[0].score).toEqual({ correct: 1, total: 2 });

    // A aula acaba no exercício: não há "próximo exercício" nem segundo pedido
    // ao banco. O modal de conclusão não salta sozinho — o aluno lê a correcção
    // e a fala de fecho e acaba no botão.
    expect(screen.queryByRole("button", { name: "Next exercise" })).toBeNull();
    expect(screen.queryByText("Exercise complete")).toBeNull();
    fireEvent.click(await screen.findByRole("button", { name: "Finish this exercise" }));

    // O fim é o modal de conclusão, com o tema e os acertos à 1.ª.
    await screen.findByText("Exercise complete");
    expect(
      mockFetch.mock.calls.filter(([url]) => url.startsWith("/api/practice/bank/next/")),
    ).toHaveLength(1);
    const done = within(screen.getByRole("dialog", { name: "Exercise complete" }));
    expect(done.getByText("Present simple")).toBeInTheDocument();
    expect(done.getByText("1/2")).toBeInTheDocument();
    expect(done.getByText("right the first time")).toBeInTheDocument();
    // O juízo por área vem da 1.ª correcção, com os títulos do resumo do step.
    expect(done.getByText("What went well")).toBeInTheDocument();
    expect(done.getByText("Adverbs of frequency")).toBeInTheDocument();
    expect(done.getByText("To work on")).toBeInTheDocument();
    expect(done.getByText("Question forms")).toBeInTheDocument();

    // O botão único do modal volta ao cartão do skill, sem pedir confirmação.
    fireEvent.click(done.getByRole("button", { name: "Back to exercises" }));
    await screen.findByText("Grammar card", {}, { timeout: 4000 });
    // O teste mais longo do ficheiro (import dinâmico do ChatInterface, dois
    // exercícios, seis idas ao servidor e a saída com confirmação): os 5 s por
    // omissão não chegam numa máquina carregada, e só a última espera pode
    // levar 4 s, o que dava "Test timed out in 5000ms" sem nenhuma asserção
    // falhada.
  }, 20_000);

  it("greets first and only asks for an exercise after \"Let's do it!\"", async () => {
    const { default: ChatInterface } = await import("../components/chat/ChatInterface");
    mockFetch.mockImplementation((url: string) => {
      if (url === "/api/auth/me/") return reply({ active_variant: "UK" });
      if (url.startsWith("/api/practice/bank/next/")) return reply({ exercise: choiceExercise });
      if (url === "/api/practice/bank/lesson-turn/") return reply({ reply: "Opening." });
      return reply({});
    });

    render(
      <MemoryRouter initialEntries={["/practice/grammar/exercises"]}>
        <Routes>
          <Route path="/practice/:skill/exercises" element={<ChatInterface purpose="practice-bank" />} />
        </Routes>
      </MemoryRouter>,
    );

    // Nada de exercício antes de o aluno dizer que está pronto.
    await screen.findByText(/Welcome to your grammar practice/);
    expect(screen.queryByRole("heading", { name: "My grammar: Present simple" })).toBeNull();
    expect(mockFetch.mock.calls.some(([url]) => url.startsWith("/api/practice/bank/next/"))).toBe(false);

    // "Give me a moment": a resposta do bot fica por baixo dos botões, que são
    // os mesmos — não há um par novo — e voltam a ficar activos.
    fireEvent.click(screen.getByRole("button", { name: "Give me a moment" }));
    await screen.findByText(/take your time/i, {}, { timeout: 4000 });
    expect(mockFetch.mock.calls.some(([url]) => url.startsWith("/api/practice/bank/next/"))).toBe(false);
    expect(screen.getAllByRole("button", { name: "Let's do it!" })).toHaveLength(1);

    await waitFor(
      () => expect(screen.getByRole("button", { name: "Let's do it!" })).not.toBeDisabled(),
      { timeout: 4000 },
    );
    fireEvent.click(screen.getByRole("button", { name: "Let's do it!" }));
    await screen.findByText("Opening.");
    expect(screen.getByRole("heading", { name: "My grammar: Present simple" })).toBeInTheDocument();
  });

  it("puts an unanswered message back in the box", async () => {
    const { default: ChatInterface } = await import("../components/chat/ChatInterface");
    mockFetch.mockImplementation((url: string, init?: { json?: Record<string, unknown> }) => {
      if (url === "/api/auth/me/") return reply({ active_variant: "UK" });
      if (url.startsWith("/api/practice/bank/next/")) return reply({ exercise: choiceExercise });
      if (url === "/api/practice/bank/lesson-turn/" && init?.json?.stage === "message") {
        return Promise.resolve({ ok: false, status: 503, json: () => Promise.resolve({}) });
      }
      if (url === "/api/practice/bank/lesson-turn/") return reply({ reply: "Opening." });
      return reply({});
    });

    render(
      <MemoryRouter initialEntries={["/practice/grammar/exercises"]}>
        <Routes>
          <Route path="/practice/:skill/exercises" element={<ChatInterface purpose="practice-bank" />} />
        </Routes>
      </MemoryRouter>,
    );

    fireEvent.click(await screen.findByRole("button", { name: "Let's do it!" }));
    await screen.findByText("Opening.");
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "Is it B?" } });
    fireEvent.keyDown(screen.getByRole("textbox"), { key: "Enter" });
    await waitFor(() => expect(screen.getByRole("textbox")).toHaveValue("Is it B?"));
    expect(screen.queryByText("Is it B?")).toBeNull();
    expect(screen.getByText(/AngloBot couldn't answer your message/)).toBeInTheDocument();
  });
});

/* ─── GuidedWritingItem ──────────────────────────────────────────────────── */

describe("guided writing", () => {
  beforeEach(resetFetch);

  it("sends the text, shows the checked feedback and allows one rewrite", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "writing",
      exercise_type: "guided_writing",
      content: {
        topic: "Working abroad",
        instructions: "Read the article, then write your paragraph.",
        task: "Write a paragraph about working abroad. Think about:",
        notes: ["family and friends"],
        word_count: "About 100 words",
        questions: [],
        source: { type: "article", title: "Working abroad", sections: [{ heading: null, text: "Lots of people work abroad." }] },
      },
    };
    mockFetch
      .mockImplementationOnce(() =>
        reply({
          exercise_id: 1,
          stage: "first",
          word_count: 5,
          word_count_target: "About 100 words",
          notes: [{ note: "family and friends", mentioned: false }],
          criteria: [{ name: "content", met: false, comment: "Too short." }],
          improvements: [{ quote: "I like it", advice: "Add a reason." }],
          strength: null,
          possible_answer: null,
          model_failed: false,
        }),
      )
      .mockImplementationOnce(() =>
        reply({
          exercise_id: 1,
          stage: "rewrite",
          word_count: 20,
          word_count_target: "About 100 words",
          notes: [{ note: "family and friends", mentioned: true }],
          criteria: [{ name: "content", met: true, comment: "Covers the topic." }],
          improvements: [],
          strength: { quote: "I miss my family", comment: "Clear." },
          possible_answer: "Working abroad has advantages.",
          model_failed: false,
        }),
      );

    render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);

    const send = screen.getByRole("button", { name: "Send for feedback" });
    expect(send).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Your text"), { target: { value: "I like it" } });
    expect(screen.getByText("3 words")).toBeInTheDocument();
    fireEvent.click(send);

    await screen.findByText("Add a reason.", { exact: false });
    expect(screen.getByText("not found")).toBeInTheDocument();
    expect(screen.getByText("To improve")).toBeInTheDocument();
    expect(mockFetch.mock.calls[0][1].json.stage).toBe("first");

    fireEvent.click(screen.getByRole("button", { name: "Rewrite" }));
    fireEvent.change(screen.getByLabelText("Rewrite"), { target: { value: "I miss my family and friends but I like it" } });
    fireEvent.click(screen.getByRole("button", { name: "Send the rewrite" }));

    await screen.findByRole("button", { name: "Next exercise" });
    expect(mockFetch.mock.calls[1][1].json.stage).toBe("rewrite");
    expect(screen.getByText("Working abroad has advantages.")).toBeInTheDocument();
    expect(screen.getByText("Met")).toBeInTheDocument();
  });
});


describe("book layouts", () => {
  beforeEach(resetFetch);

  it("formats the book's italics in the topic, the instructions and the sentences, and keeps labels plain", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      content: {
        ...choiceExercise.content,
        topic: "*be*: positive and negative",
        instructions: "Select the correct form of the verb *be*. **Use contractions.**",
        questions: [{ number: 1, stem: "It [[1]] *very* hot in August.", options: { A: "'re", B: "'s" } }],
      },
    };
    const { container } = render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);
    // O tema não é desenhado no bloco, mas dá o nome à secção para os
    // leitores de ecrã.
    expect([...container.querySelectorAll("em")].map((node) => node.textContent)).toEqual(["be", "very"]);
    expect(container.querySelector("strong")?.textContent).toBe("Use contractions.");
    expect(container.textContent).not.toContain("*");
    expect(screen.getByRole("region", { name: "be: positive and negative" })).toBeInTheDocument();
  });

  it("draws the book's speech bubbles and shows the printed letters inside an empty gap", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "vocabulary",
      exercise_type: "gap_word_box",
      content: {
        topic: "Adjectives",
        instructions: "Select a gap, then select the adjective from the box.",
        box: ["brilliant", "Brazilian", "warm"],
        example: { stem: "He's [[0]].", bubble: "I'm from Brazil.", answer: "Brazilian" },
        questions: [{ number: 1, stem: "My father's a [[1]] doctor.", bubble: "Look at my dad!", hint: "b…t" }],
      },
    };
    const { container } = render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);
    expect([...container.querySelectorAll("figure blockquote")].map((node) => node.textContent)).toEqual(["I'm from Brazil.", "Look at my dad!"]);
    expect(container.querySelector("figure figcaption")?.textContent).toBe("Speech bubble");

    const gap = screen.getByRole("button", { name: "Gap 1, letters given: b…t" });
    expect(gap).toHaveTextContent("b…t");
    fireEvent.click(gap);
    fireEvent.click(screen.getByRole("button", { name: "brilliant" }));
    expect(screen.getByRole("button", { name: "Gap 1: brilliant" })).toHaveTextContent("brilliant");
  });

  it("shows the book's separate mini-dialogues as numbered cards, with the example apart", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      exercise_type: "gap_verb_form",
      content: {
        topic: "*be*: questions and short answers",
        instructions: "Type the correct form of *be* in each gap.",
        verb: "be",
        lines: [
          { speaker: "A", text: "Are you Brazilian?", conversation: 0 },
          { speaker: "B", text: "Yes, [[0]].", conversation: 0 },
          { speaker: "A", text: "Is David a good tennis player?", conversation: 1 },
          { speaker: "B", text: "No, [[1]].", conversation: 1 },
          { speaker: "A", text: "Is Antalya a friendly city?", conversation: 2 },
          { speaker: "B", text: "Yes, [[2]].", conversation: 2 },
        ],
        example: { verb: "be", answer: "I am" },
        questions: [{ number: 1, verb: "be" }, { number: 2, verb: "be" }],
      },
    };
    const { container } = render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);
    const cards = [...container.querySelectorAll<HTMLElement>("div.flex.gap-3.rounded-2xl")];
    expect(cards).toHaveLength(3);
    expect(cards[0]).toHaveTextContent("Example");
    expect(cards[0]).toHaveTextContent("I am");
    // Cada conversa leva o seu número à frente; com uma lacuna só, a lacuna não
    // o repete ao lado.
    expect(cards.slice(1).map((card) => card.querySelector("span")?.textContent)).toEqual(["1.", "2."]);
    expect(cards[1].querySelector(".gap-number")).toBeNull();
    expect(within(cards[1]).getByRole("textbox", { name: "Answer for question 1" })).toBeInTheDocument();
    expect(cards[1]).toHaveTextContent("Is David a good tennis player?");
  });

  it("does not repeat the order to a learner who got it right the first time", async () => {
    // Sem os falantes, o bloco do fim é só a repetição do que o aluno acabou
    // de ordenar: a quem acertou tudo à primeira não diz nada.
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "speaking",
      exercise_type: "excerpt_order",
      content: {
        topic: "Meeting new people",
        instructions: "Put the conversation in the correct order.",
        excerpts: [
          { number: 1, text: "Megan: Nice to meet you too, Sophie." },
          { number: 2, text: "Sophia: Nice to meet you, Megan." },
          { number: 3, text: "David: This is Megan Jackson." },
        ],
        questions: [{ number: 1 }, { number: 2 }, { number: 3 }],
      },
    };
    mockFetch.mockImplementationOnce(() =>
      reply(grade({
        final: true, correct_count: 3, total: 3, all_correct: true,
        results: [
          { number: 1, correct: true, given: "3", retry_allowed: false, correct_answer: "3", clue: null },
          { number: 2, correct: true, given: "2", retry_allowed: false, correct_answer: "2", clue: null },
          { number: 3, correct: true, given: "1", retry_allowed: false, correct_answer: "1", clue: null },
        ],
      })),
    );

    render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);
    const groups = screen.getAllByRole("group");
    fireEvent.click(groups[0].querySelectorAll("button")[2]);
    fireEvent.click(groups[1].querySelectorAll("button")[1]);
    fireEvent.click(groups[2].querySelectorAll("button")[0]);
    fireEvent.click(screen.getByRole("button", { name: "Check answers" }));

    await screen.findByText("3 out of 3 correct");
    expect(screen.queryByText(/in the right order/)).toBeNull();
  });

  it("hides who says each line while ordering a conversation and shows it, line by line, at the end", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "speaking",
      exercise_type: "excerpt_order",
      content: {
        topic: "Asking for and giving information",
        instructions: "Select the position of each line to put the conversation in the correct order.",
        excerpts: [
          { number: 1, text: "No problem." },
          { number: 2, text: "Hello. How can I help?" },
          { number: 3, text: "Hi. I'd like to do a German class." },
        ],
        given: { number: 2, position: 1 },
        questions: [{ number: 1 }, { number: 3 }],
      },
    };
    mockFetch.mockImplementationOnce(() =>
      reply(grade({
        final: true, correct_count: 2, all_correct: true,
        results: [
          { number: 1, correct: true, given: "3", retry_allowed: false, correct_answer: "3", clue: "c" },
          { number: 3, correct: true, given: "2", retry_allowed: false, correct_answer: "2", clue: "c" },
        ],
        speakers: { "1": "A", "2": "A", "3": "B" },
      })),
    );
    const { container } = render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);
    // antes da correcção final, nenhuma fala diz quem a diz
    expect(container.querySelector("dl")).toBeNull();
    const groups = screen.getAllByRole("group");
    fireEvent.click(groups[0].querySelectorAll("button")[2]);
    fireEvent.click(groups[2].querySelectorAll("button")[1]);
    fireEvent.click(screen.getByRole("button", { name: "Check answers" }));

    await waitFor(() => expect(screen.getByText("The conversation in the right order")).toBeInTheDocument());
    const final = container.querySelector("dl")!;
    expect([...final.querySelectorAll("dt")].map((node) => node.textContent)).toEqual(["A", "B", "A"]);
    expect([...final.querySelectorAll("dd")].map((node) => node.textContent)).toEqual([
      "Hello. How can I help?", "Hi. I'd like to do a German class.", "No problem.",
    ]);
  });

  it("shows a letter with the book's paragraph numbers in a reading", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "reading",
      exercise_type: "reading_multiple_choice",
      content: {
        topic: "A letter about my family",
        instructions: "Read the **letter**, then answer the questions.",
        source: {
          type: "letter",
          text: "Dear Laila,\n\nHere is a photo.\n\nBest wishes,\nElena",
          paragraphs: [
            { number: null, text: "Dear Laila," },
            { number: 1, text: "Here is a photo." },
            { number: null, text: "Best wishes,\nElena" },
          ],
        },
        parts: [{ instructions: "Select what each paragraph is about.", example: null }],
        questions: [{ number: 1, part: 0, stem: "Paragraph 1 is about …", options: { A: "Elena's dogs.", B: "Elena and her mum." } }],
      },
    };
    const { container } = render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);
    const letter = container.querySelector("article")!;
    expect([...letter.querySelectorAll("span[aria-hidden=true]")].map((node) => node.textContent)).toEqual(["", "1", ""]);
    expect(letter.querySelector(".sr-only")?.textContent).toBe("Paragraph 1: ");
    expect(letter).toHaveTextContent("Dear Laila,");
    expect(container.textContent).not.toContain("From:");
  });

  it("shows the model letter without numbers, and the fact files with the book's icons", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const labels = ["Name", "Age", "Nationality", "Lives in", "Hometown", "Job/Occupation", "Likes"];
    const letter: BankExercise = {
      ...choiceExercise,
      skill: "writing",
      exercise_type: "guided_writing",
      content: {
        topic: "A letter about my family",
        instructions: "Read Elena's letter, then write your letter.",
        task: "Write a letter to a new friend in China.",
        questions: [],
        source: { type: "letter", title: null, sections: [{ heading: null, text: "Dear Laila," }, { heading: null, text: "Here is a photo." }] },
      },
    };
    const first = render(<PracticeExerciseBlock exercise={letter} variant="UK" onNext={() => {}} onBack={() => {}} />);
    expect(first.container.querySelector("article")).toHaveTextContent("Here is a photo.");
    expect(first.container.querySelectorAll("article span[aria-hidden=true]")).toHaveLength(0);
    first.unmount();

    const profile: BankExercise = {
      ...letter,
      content: {
        topic: "A personal profile",
        instructions: "Read Andrea's fact file and personal profile.",
        task: "Use the information in the fact file to write a personal profile about this person.",
        questions: [],
        source: {
          type: "profile",
          title: "Personal profile",
          fact_file: labels.map((label) => ({ label, value: `model ${label}` })),
          sections: [{ heading: null, text: "This is Andrea Rossi." }],
        },
        fact_file: labels.map((label) => ({ label, value: `task ${label}` })),
      },
    };
    const { container } = render(<PracticeExerciseBlock exercise={profile} variant="UK" onNext={() => {}} onBack={() => {}} />);
    const files = [...container.querySelectorAll("section dl")];
    expect(files).toHaveLength(2);
    for (const file of files) {
      expect(file.querySelectorAll("svg[aria-hidden=true]")).toHaveLength(7);
      expect([...file.querySelectorAll("dt")].map((node) => node.textContent)).toEqual(labels.map((label) => `${label}:`));
    }
    expect(files[1]).toHaveTextContent("task Name");
    expect(screen.getByRole("heading", { name: "Personal profile" })).toHaveClass("font-serif");
  });

  it("fills a box part of a listening with words, without a second bar stuck to the top", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "listening",
      exercise_type: "listening_multiple_choice",
      content: {
        topic: "Meeting someone new",
        instructions: "Play the conversation, then answer the questions.",
        audio: { file: "listening_01.mp3", plays_allowed: 2 },
        parts: [
          { instructions: "Select the best ending for each sentence.", example: null },
          { instructions: "Select a gap, then select the word from the box.", example: { stem: "They meet at a [[0]] club.", answer: "football" }, box: ["football", "Spanish", "plays"] },
        ],
        questions: [
          { number: 1, part: 0, stem: "They go to …", options: { A: "the same club.", B: "the same school." } },
          { number: 2, part: 1, stem: "Pedro is [[2]].", options: undefined },
          { number: 3, part: 1, stem: "Kerem [[3]] football.", options: undefined },
        ],
      },
    };
    mockFetch.mockImplementationOnce(() => reply(grade({ final: true, correct_count: 3, total: 3, all_correct: true, results: [] })));
    const { container } = render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);
    expect(container.querySelectorAll(".sticky-exercise-top")).toHaveLength(1);
    expect(screen.getByRole("button", { name: "football" })).toBeDisabled();

    fireEvent.click(screen.getByRole("button", { name: /the same club/ }));
    fireEvent.click(screen.getByRole("button", { name: "Gap 2" }));
    fireEvent.click(screen.getByRole("button", { name: "Spanish" }));
    fireEvent.click(screen.getByRole("button", { name: "Gap 3" }));
    fireEvent.click(screen.getByRole("button", { name: "plays" }));
    fireEvent.click(screen.getByRole("button", { name: "Check answers" }));
    await waitFor(() => expect(mockFetch).toHaveBeenCalled());
    const body = mockFetch.mock.calls[0][1].json;
    expect(body.answers).toEqual({ "1": "A", "2": "Spanish", "3": "plays" });
  });
});

describe("formatos do C1: maiúscula na lacuna e contador de frases", () => {
  it("a lacuna começa uma frase no início da linha e depois de . ! ? …", () => {
    expect(startsSentence("")).toBe(true);
    expect(startsSentence("Twenty years. ")).toBe(true);
    expect(startsSentence("Really? \u201c")).toBe(true);
    expect(startsSentence("... it Or ")).toBe(false);
    expect(startsSentence("a(n) ")).toBe(false);
  });

  it("a palavra da caixa ganha maiúscula só no início de frase", () => {
    expect(gapDisplayForm("unfortunately", "the English-speaking environment. ")).toBe("Unfortunately");
    expect(gapDisplayForm("extremely", "has become a(n) ")).toBe("extremely");
    expect(gapDisplayForm("", "")).toBe("");
  });

  it("conta frases como o backend (count_sentences)", () => {
    expect(countSentences("I'm in two minds about this. It is interesting! Isn't it?")).toBe(3);
    expect(countSentences("No full stop at the end")).toBe(1);
    expect(countSentences("Wait... what?!")).toBe(2);
    expect(countSentences("")).toBe(0);
    expect(countSentences(" . ! ")).toBe(0);
  });
});

describe("formatos do C2", () => {
  const exercise = (type: string, content: Record<string, unknown>): BankExercise =>
    ({ id: 9, unit_code: "C2_U1", level: "C2", skill: "grammar", exercise_type: type, media_folder: "x", content } as unknown as BankExercise);

  it("parte o texto da formação de palavras em texto e lacunas com a base", () => {
    expect(splitBaseGaps("a healthy [[0:INJECT]] of cash through [[1:PARTNER]].")).toEqual([
      "a healthy ", { number: 0, base: "INJECT" }, " of cash through ", { number: 1, base: "PARTNER" }, ".",
    ]);
    expect(formatSeconds(95.4)).toBe("1:35");
    expect(formatSeconds(0)).toBe("0:00");
    expect(plainText("A: __I'm afraid__ you've got the *wrong* number.")).toBe("A: I'm afraid you've got the wrong number.");
  });

  it("key word transformation: palavra-chave, lacuna e contador de palavras, sem bloquear", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    mockFetch.mockReset();
    const ex = exercise("key_word_transformation", {
      topic: "Key word transformations", instructions: "Complete the second sentence.", word_limits: [3, 8],
      questions: [{ number: 1, sentence: "In an emergency, Peter is someone you can always rely on.", keyword: "down", template: "Peter ........... in an emergency." }],
    });
    render(<PracticeExerciseBlock exercise={ex} variant="UK" onNext={() => {}} onBack={() => {}} />);
    screen.getByText("Key word:", { exact: false });
    const gap = screen.getByRole("textbox", { name: "Answer for question 1" });
    fireEvent.change(gap, { target: { value: "let down" } });
    screen.getByText(/2 words \(use 3–8\) — too few words/);
    expect(screen.getByRole("button", { name: "Check answers" })).not.toBeDisabled();
    mockFetch.mockImplementationOnce(() => reply(grade({ final: false, results: [{ number: 1, correct: false, given: "let down", retry_allowed: true, correct_answer: null, clue: "A phrasal verb with let." }] })));
    fireEvent.click(screen.getByRole("button", { name: "Check answers" }));
    await waitFor(() => screen.getByText("A phrasal verb with let."));
    expect(mockFetch.mock.calls[0][1].json.answers).toEqual({ "1": "let down" });
  });

  it("gapped sentences: escrever uma vez preenche as três lacunas", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const ex = exercise("gapped_sentences", {
      topic: "One word, several meanings", instructions: "Write one word.",
      questions: [{ number: 1, sentences: ["the best person to [[1]] is Mr Gardener.", "we should [[1]] the problem.", "As we [[1]] New York harbour."] }],
    });
    const { container } = render(<PracticeExerciseBlock exercise={ex} variant="UK" onNext={() => {}} onBack={() => {}} />);
    expect(container.querySelectorAll("input[type=text]")).toHaveLength(1);
    fireEvent.change(screen.getByRole("textbox", { name: /one word for the three gaps/ }), { target: { value: "approach" } });
    const items = container.querySelectorAll("ul li");
    expect(items[1].textContent).toContain("approach");
    expect(items[2].textContent).toContain("approach");
  });

  it("matching com diálogos: partes sublinhadas com a letra, pela ordem", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const ex = exercise("matching", {
      topic: "Telephone conversations", instructions: "Use each letter once.",
      options: { A: "I'm afraid", B: "Not at all" }, exchange: false, example: null,
      dialogues: [[{ speaker: "A", text: "__I'm afraid__ you've got the wrong number." }], [{ speaker: "B", text: "__Not at all__. Bye." }]],
      questions: [{ number: 1, stem: "I'm sorry, but …" }],
    });
    const { container } = render(<PracticeExerciseBlock exercise={ex} variant="UK" onNext={() => {}} onBack={() => {}} />);
    const underlined = [...container.querySelectorAll("u")];
    expect(underlined.map((node) => node.textContent)).toEqual(["I'm afraid", "Not at all"]);
    expect(underlined[1].nextElementSibling?.textContent).toContain("B");
    expect(container.textContent).not.toContain("__");
  });

  it("parte escrita do listening: frases com a lacuna a escrever", async () => {
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    mockFetch.mockReset();
    const ex = exercise("listening_multiple_choice", {
      topic: "Long-distance communication", instructions: "Play the interview.",
      audio: { file: "listening_01.mp3", plays_allowed: 2 },
      parts: [{ instructions: "Complete each sentence.", example: null, write: true }],
      questions: [{ number: 1, part: 0, stem: "The Romans relied upon a [[1]] of messengers.", options: null }],
    });
    render(<PracticeExerciseBlock exercise={ex} variant="UK" onNext={() => {}} onBack={() => {}} />);
    fireEvent.change(screen.getByRole("textbox", { name: "Answer for question 1" }), { target: { value: "relay" } });
    mockFetch.mockImplementationOnce(() => reply(grade({ final: true, correct_count: 1, total: 1, all_correct: true, results: [{ number: 1, correct: true, given: "relay", retry_allowed: false, correct_answer: "relay", clue: null }] })));
    fireEvent.click(screen.getByRole("button", { name: "Check answers" }));
    await waitFor(() => expect(mockFetch).toHaveBeenCalled());
    expect(mockFetch.mock.calls[0][1].json.answers).toEqual({ "1": "relay" });
  });
});

describe("guided writing — tópico por decidir", () => {
  beforeEach(resetFetch);

  it("says nothing about a topic the server could not judge", async () => {
    // Um tópico que o servidor não confirma não pode sair como "not found":
    // o aluno leria "não encontrado" no nome que acabou de escrever.
    const { PracticeExerciseBlock } = await import("../components/dashboard/practice/bank/PracticeExerciseBlock");
    const exercise: BankExercise = {
      ...choiceExercise,
      skill: "writing",
      exercise_type: "guided_writing",
      content: {
        topic: "A personal profile",
        instructions: "Write your profile.",
        task: "Write about you.",
        notes: ["your favourite film"],
        word_count: "two or three sentences",
        questions: [],
      },
    };
    mockFetch.mockImplementationOnce(() =>
      reply({
        exercise_id: 1,
        stage: "first",
        word_count: 3,
        word_count_target: "two or three sentences",
        notes: [{ note: "your favourite film", mentioned: null }],
        criteria: [{ name: "content", met: true, comment: "Good." }],
        improvements: [],
        strength: null,
        possible_answer: null,
        model_failed: false,
      }),
    );

    render(<PracticeExerciseBlock exercise={exercise} variant="UK" onNext={() => {}} onBack={() => {}} />);
    fireEvent.change(screen.getByLabelText("Your text"), { target: { value: "I'm Rita." } });
    fireEvent.click(screen.getByRole("button", { name: "Send for feedback" }));

    await screen.findByText("your favourite film");
    expect(screen.queryByText("not found")).toBeNull();
    expect(screen.queryByText("mentioned")).toBeNull();
  });
});
