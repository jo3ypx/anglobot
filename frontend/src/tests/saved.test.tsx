/**
 * src/tests/saved.test.tsx
 *
 * O cartão Guardados (pages/dashboard/practice/Saved.tsx): os
 * filtros com contagens e aria-pressed; a palavra vê-se num modal com as
 * mesmas marcas e retira-se depois de confirmar; a secção abre no sítio e
 * retira-se pelo Guardada do título, com o aviso anunciado.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent, cleanup, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import React from "react";
import { savedCounts } from "../lib/savedFilters";

/** Pedidos autenticados, programados em cada teste. */
const mockFetch = vi.fn();
vi.mock("../hooks/auth/useAuthFetch", () => ({
  useAuthFetch: () => mockFetch,
}));

/** Resposta com o estado e os dados dados. */
const reply = (data: unknown, status = 200) =>
  Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(data) });

/** Uma palavra guardada, com definições, exemplos e marcas. */
const WORD = {
  id: 5,
  word: "gorgeous",
  level: "B1",
  variant: "UK",
  definitions: ["Very beautiful.", "Very pleasant."],
  examples: ["What a gorgeous day!", "The food was gorgeous."],
  details: { phonetic: "/ˈɡɔː.dʒəs/", type: "adjective", is_idiom: true },
};

/** Uma secção de ficha guardada, com o bloco de texto que ela mostra. */
const SECTION = {
  id: 9,
  unit_code: "A1_U1",
  unit_title: "Hello",
  unit_order: 1,
  level: "A1",
  skill: "grammar",
  section_id: "be",
  section: { title: "The verb *be*", blocks: [{ type: "text", text: "I am, you are." }] },
  saved_at: "2026-09-20T10:00:00Z",
};

/** A página, importada em cada teste depois de o fetch estar programado. */
let Page: React.FC;

/** Monta a página na sua rota. */
function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/dashboard/practice/saved"]}>
      <Routes>
        <Route path="/dashboard/practice/saved" element={<Page />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("contagens dos filtros", () => {
  it("conta as palavras e as secções de cada ficha", () => {
    expect(savedCounts(2, [{ skill: "grammar" }, { skill: "grammar" }, { skill: "writing" }])).toEqual({
      words: 2, vocabulary: 0, grammar: 2, speaking: 0, writing: 1,
    });
  });
});

describe("Guardados", () => {
  let words: typeof WORD[];
  let sections: typeof SECTION[];

  beforeEach(async () => {
    words = [WORD];
    sections = [SECTION];
    mockFetch.mockReset();
    mockFetch.mockImplementation((url: string, options?: { method?: string }) => {
      if (url.startsWith("/api/auth/me/")) return reply({ active_variant: "UK", cefr_level: "A1" });
      if (url.startsWith("/api/vocabulary/bank/")) return reply(words);
      if (url.startsWith("/api/practice/saved-sections/?")) return reply({ sections });
      if (url === `/api/vocabulary/${WORD.id}/` && options?.method === "DELETE") {
        words = [];
        return Promise.resolve({ ok: true, status: 204, json: () => Promise.resolve(null) });
      }
      if (url === `/api/practice/saved-sections/${SECTION.id}/` && options?.method === "DELETE") {
        sections = [];
        return Promise.resolve({ ok: true, status: 204, json: () => Promise.resolve(null) });
      }
      return reply({});
    });
    Page = (await import("../pages/dashboard/practice/Saved")).default;
  });
  afterEach(cleanup);

  it("abre nas palavras, com os filtros e as contagens", async () => {
    renderPage();
    const words = await screen.findByRole("button", { name: /Words \(1\)/ }, { timeout: 4000 });
    expect(words.getAttribute("aria-pressed")).toBe("true");
    const grammar = screen.getByRole("button", { name: /Grammar \(1\)/ });
    expect(grammar.getAttribute("aria-pressed")).toBe("false");
    // Só os filtros com alguma coisa.
    expect(screen.queryByRole("button", { name: /Writing \(/ })).toBeNull();
  });

  it("vê a palavra num modal com as marcas e retira-a depois de confirmar", async () => {
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: "View gorgeous" }, { timeout: 4000 }));
    const dialog = await screen.findByRole("dialog", { name: "gorgeous" });
    expect(within(dialog).getByTestId("word-chips").querySelectorAll("[data-chip]")).toHaveLength(5);
    fireEvent.click(within(dialog).getByRole("button", { name: /^remove$/i }));
    const confirm = await screen.findByRole("dialog", { name: "Remove this word?" });
    fireEvent.click(within(confirm).getByRole("button", { name: /^remove$/i }));
    await waitFor(() => expect(screen.queryByRole("button", { name: "View gorgeous" })).toBeNull());
    expect(mockFetch.mock.calls.some(([url, o]) => url === "/api/vocabulary/5/" && o?.method === "DELETE")).toBe(true);
  });

  it("abre a secção no sítio e retira-a pelo Guardada, com o aviso", async () => {
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: /Grammar \(1\)/ }, { timeout: 4000 }));
    // As secções ficam numa gaveta de nível, com a unidade pelo nome do
    // roadmap, como nas páginas de skill.
    expect(screen.getByRole("button", { name: /A1/ })).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("heading", { name: "Unit 1 — Hello" })).toBeInTheDocument();
    const toggle = screen.getByRole("button", { name: "The verb be" });
    expect(toggle.getAttribute("aria-expanded")).toBe("false");
    fireEvent.click(toggle);
    expect(toggle.getAttribute("aria-expanded")).toBe("true");
    const saved = screen.getByRole("button", { name: "Saved: The verb be" });
    expect(saved.getAttribute("aria-pressed")).toBe("true");
    fireEvent.click(saved);
    await waitFor(() => expect(screen.getByRole("status").textContent).toBe("Section removed from your saved items"));
    expect(
      mockFetch.mock.calls.some(([url, o]) => url === "/api/practice/saved-sections/9/" && o?.method === "DELETE"),
    ).toBe(true);
  });
});
