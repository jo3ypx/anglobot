/**
 * src/tests/wordOfTheDay.test.tsx
 *
 * A Word of the Day: o WordEntry desenha todas as marcas num só contentor e
 * cada definição com o seu exemplo na mesma célula; o Guardar grava a palavra
 * com as marcas, o botão passa a Guardada e o atalho Ver guardados (n) conta-a.
 * O atalho só aparece com alguma coisa guardada — sem nada, não leva a lado
 * nenhum. A lista, o Ver e o Retirar estão no cartão Guardados
 * (saved.test.tsx).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent, cleanup, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import React from "react";

/** Pedidos autenticados, programados em cada teste. */
const mockFetch = vi.fn();
vi.mock("../hooks/auth/useAuthFetch", () => ({
  useAuthFetch: () => mockFetch,
}));

/** Resposta com o estado e os dados dados. */
const reply = (data: unknown, status = 200) =>
  Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(data) });

/** A palavra do dia, como o backend a devolve. */
const WORD = {
  word: "gorgeous",
  phonetic: "/ˈɡɔː.dʒəs/",
  type: "adjective",
  level: "B1",
  variant: "UK",
  definitions: ["Very beautiful.", "Very pleasant."],
  examples: ["What a gorgeous day!", "The food was gorgeous."],
  is_idiom: true,
};

/** A mesma palavra já guardada, como aparece na lista das guardadas. */
const SAVED = {
  id: 5,
  word: "gorgeous",
  level: "B1",
  variant: "UK",
  definitions: WORD.definitions,
  examples: WORD.examples,
  details: { phonetic: WORD.phonetic, type: "adjective", is_idiom: true },
};

/** A página, importada em cada teste depois de o fetch estar programado. */
let Page: React.FC;

/** Monta a página na sua rota. */
function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/dashboard/practice/word-of-the-day"]}>
      <Routes>
        <Route path="/dashboard/practice/word-of-the-day" element={<Page />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("WordEntry", () => {
  afterEach(cleanup);

  it("puts every mark in one row and each example with its definition", async () => {
    const { WordEntry } = await import("../components/dashboard/practice/word/WordEntry");
    render(<WordEntry entry={{ ...WORD, plural: "", is_phrasal_verb: false }} />);
    const chips = screen.getByTestId("word-chips");
    // Nível, tipo, fonética, variante e idiom: todas no mesmo contentor e com a
    // mesma forma (o Chip).
    expect(chips.querySelectorAll("[data-chip]")).toHaveLength(5);
    const heights = [...chips.querySelectorAll("[data-chip]")].map((chip) => chip.className.match(/\bh-\d+\b/)?.[0]);
    expect(new Set(heights)).toEqual(new Set(["h-7"]));
    const cells = screen.getAllByTestId("word-definition");
    expect(cells).toHaveLength(2);
    expect(within(cells[0]).getByText("Very beautiful.")).toBeInTheDocument();
    expect(within(cells[0]).getByText("What a gorgeous day!")).toBeInTheDocument();
    expect(within(cells[1]).getByText("The food was gorgeous.")).toBeInTheDocument();
  });
});

describe("WordOfTheDay", () => {
  let saved: typeof SAVED[];

  beforeEach(async () => {
    saved = [];
    mockFetch.mockReset();
    mockFetch.mockImplementation((url: string, options?: { method?: string; json?: unknown }) => {
      if (url.startsWith("/api/auth/me/")) return reply({ active_variant: "UK", cefr_level: "B1" });
      if (url.startsWith("/api/feature-flags/")) return reply({});
      if (url.startsWith("/api/dictionary/random-word/")) return reply(WORD);
      if (url.startsWith("/api/vocabulary/bank/")) return reply(saved);
      if (url === "/api/vocabulary/add/") {
        saved = [SAVED];
        return reply(SAVED);
      }
      if (url === `/api/vocabulary/${SAVED.id}/` && options?.method === "DELETE") {
        saved = [];
        return Promise.resolve({ ok: true, status: 204, json: () => Promise.resolve(null) });
      }
      return reply({});
    });
    Page = (await import("../pages/dashboard/practice/WordOfTheDay")).default;
  });
  afterEach(cleanup);

  it("saves the word with its marks and lists it, and the button says Saved", async () => {
    renderPage();
    const save = await screen.findByRole("button", { name: /save word/i }, { timeout: 4000 });
    // Sem nada guardado não há atalho: não teria para onde levar.
    expect(screen.queryByRole("button", { name: /View saved/ })).toBeNull();
    fireEvent.click(save);

    await screen.findByRole("button", { name: /^saved$/i });
    const call = mockFetch.mock.calls.find(([url]) => url === "/api/vocabulary/add/");
    expect(call?.[1].json).toMatchObject({
      word: "gorgeous",
      definitions: WORD.definitions,
      examples: WORD.examples,
      details: { phonetic: WORD.phonetic, type: "adjective", is_idiom: true },
    });
    expect(screen.getByRole("button", { name: "View saved (1)" })).toBeInTheDocument();
    // A página da palavra não tem a lista: vê-se e retira-se nos Guardados.
    expect(screen.queryByRole("button", { name: "View gorgeous" })).toBeNull();
  });

  it("knows a word saved before this visit", async () => {
    saved = [SAVED];
    renderPage();
    const button = await screen.findByRole("button", { name: /^saved$/i }, { timeout: 4000 });
    expect((button as HTMLButtonElement).disabled).toBe(true);
  });
});
