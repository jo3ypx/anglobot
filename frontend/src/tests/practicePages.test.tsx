/**
 * src/tests/practicePages.test.tsx
 *
 * Páginas dos cartões do Practice: modal de entrada e de saída com o nome do
 * cartão em todas elas, uma só saída por página — o X do cabeçalho com a lista
 * à vista, o botão do meio quando não há nada para mostrar — e sem o botão
 * "Começar a praticar", que repetia o que um exercício da lista já faz.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent, cleanup, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import React from "react";

/** Pedidos autenticados, programados em cada teste. */
const mockFetch = vi.fn();
vi.mock("../hooks/auth/useAuthFetch", () => ({
  useAuthFetch: () => mockFetch,
}));

/** Resposta bem-sucedida com os dados dados. */
const reply = (data: unknown) =>
  Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(data) });

/** Um exercício na lista da página do skill, por fazer. */
const EXERCISE = {
  id: 7,
  unit_code: "A1-U1",
  unit_title: "Hello!",
  unit_order: 1,
  level: "A1",
  exercise_type: "gap_multiple_choice",
  topic: "Countries",
  done: false,
  last_attempt: null,
};

/** Monta a página do skill de gramática, com a rota de volta ao Practice. */
function renderSkill() {
  return render(
    <MemoryRouter initialEntries={["/dashboard/practice/grammar"]}>
      <Routes>
        <Route
          path="/dashboard/practice/grammar"
          element={<SkillPage />}
        />
        <Route path="/dashboard/practice" element={<p>Practice hub</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

// Carregado uma vez por ficheiro: o componente é o mesmo em todos os testes.
let SkillPage: React.FC;

describe("PracticeSkill", () => {
  beforeEach(async () => {
    mockFetch.mockReset();
    const module = await import("../pages/dashboard/practice/PracticeSkill");
    const Page = module.default;
    SkillPage = () => <Page skill="grammar" />;
  });
  afterEach(cleanup);

  it("opens with the card's own loading modal", async () => {
    mockFetch.mockImplementation((url: string) => {
      if (url.startsWith("/api/practice/bank/list/")) {
        // A lista demora: o modal de entrada fica à vista entretanto.
        return new Promise((resolve) =>
          setTimeout(
            () => resolve({ ok: true, status: 200, json: () => Promise.resolve({ exercises: [EXERCISE] }) }),
            80,
          ),
        );
      }
      return reply({});
    });

    renderSkill();
    // O modal de entrada diz o nome do cartão, como nas outras páginas.
    await screen.findByText("Opening My grammar...");
    await screen.findByText("Countries", {}, { timeout: 4000 });
    // O modal fecha-se com a animação do Modal; o que importa é que o aluno
    // viu o nome do cartão enquanto a página carregava.
    await waitFor(() => expect(screen.queryByText("Opening My grammar...")).toBeNull(), { timeout: 4000 });
  });

  it("has no 'start practising' button and only the X to leave", async () => {
    mockFetch.mockImplementation((url: string) =>
      url.startsWith("/api/practice/bank/list/") ? reply({ exercises: [EXERCISE] }) : reply({}),
    );

    renderSkill();
    await screen.findByText("Countries");
    expect(screen.queryByRole("button", { name: /start practis/i })).toBeNull();
    // A unidade separa os exercícios, com o nome do roadmap.
    expect(screen.getByRole("heading", { name: "Unit 1 — Hello!" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Back to practice" }));
    await screen.findByText("Practice hub", {}, { timeout: 4000 });
  });

  it("replaces the header X with the middle button when there is nothing to show", async () => {
    mockFetch.mockImplementation((url: string) =>
      url.startsWith("/api/practice/bank/list/") ? reply({ exercises: [] }) : reply({}),
    );

    renderSkill();
    await screen.findByText(/No exercises here yet/i);
    // Uma saída só: o botão do estado vazio, sem o X do cabeçalho.
    await waitFor(() =>
      expect(screen.getAllByRole("button", { name: "Back to practice" })).toHaveLength(1),
    );

    fireEvent.click(screen.getByRole("button", { name: "Back to practice" }));
    await screen.findByText("Practice hub", {}, { timeout: 4000 });
  });
});
