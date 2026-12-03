/**
 * src/tests/practiceCards.test.tsx
 *
 * Páginas dos skills do Practice (PracticeSkill): a variante e o nível da conta
 * (hooks/dashboard/practice/useLearnerSettings.ts) e a garantia de que nenhum
 * pedido de dados sai antes de a variante ser conhecida — uma conta US nunca
 * recebe conteúdo UK.
 */
import { beforeEach, describe, it, expect, vi } from "vitest";
import { render, renderHook, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import React from "react";

/** Pedidos autenticados. Criado com `vi.hoisted` para existir antes dos `vi.mock`. */
const { mockFetch } = vi.hoisted(() => ({ mockFetch: vi.fn() }));

vi.mock("../hooks/auth/useAuthFetch", () => ({ useAuthFetch: () => mockFetch }));

/** Resposta com os dados dados, bem-sucedida por omissão. */
const reply = (data: unknown, ok = true) => Promise.resolve({ ok, json: () => Promise.resolve(data) });

/** O perfil responde depois dos outros pedidos, como numa rede lenta. */
const slowProfile = (data: unknown) =>
  new Promise((resolve) => setTimeout(() => resolve({ ok: true, json: () => Promise.resolve(data) }), 30));

describe("useLearnerSettings", () => {
  beforeEach(() => {
    mockFetch.mockReset();
  });

  it("is not ready until the account profile has been read", async () => {
    mockFetch.mockImplementation(() => slowProfile({ active_variant: "US", cefr_level: "B2" }));
    const { useLearnerSettings } = await import("../hooks/dashboard/practice/useLearnerSettings");
    const { result } = renderHook(() => useLearnerSettings());

    expect(result.current.ready).toBe(false);
    await waitFor(() => expect(result.current.ready).toBe(true));
    expect(result.current.variant).toBe("US");
    expect(result.current.cefrLevel).toBe("B2");
  });

  it("falls back to UK and A1 when the profile cannot be read, and is still ready", async () => {
    mockFetch.mockImplementation(() => reply({}, false));
    const { useLearnerSettings } = await import("../hooks/dashboard/practice/useLearnerSettings");
    const { result } = renderHook(() => useLearnerSettings());

    await waitFor(() => expect(result.current.ready).toBe(true));
    expect(result.current.variant).toBe("UK");
    expect(result.current.cefrLevel).toBe("A1");
  });
});

describe("practice skill pages", () => {
  beforeEach(() => {
    mockFetch.mockReset();
  });

  it("only asks for the bank of the account's variant, once", async () => {
    mockFetch.mockImplementation((url: string) =>
      url === "/api/auth/me/" ? slowProfile({ active_variant: "US" }) : reply({ exercises: [] }),
    );
    const { default: PracticeSkill } = await import("../pages/dashboard/practice/PracticeSkill");
    render(
      <MemoryRouter>
        <PracticeSkill skill="grammar" />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(mockFetch).toHaveBeenCalledWith("/api/practice/bank/list/?skill=grammar&variant=US"),
    );
    const bankCalls = mockFetch.mock.calls.filter(([url]) => String(url).startsWith("/api/practice/bank/list/"));
    expect(bankCalls).toHaveLength(1);
  });

  it("lists the unlocked exercises by level, unit and format, opens one, and the X goes back to Practice", async () => {
    mockFetch.mockImplementation((url: string) =>
      url === "/api/auth/me/"
        ? reply({ active_variant: "UK" })
        : reply({
            exercises: [
              { id: 7, unit_code: "A1_U1", unit_title: "Hello!", unit_order: 1, level: "A1", exercise_type: "gap_multiple_choice", topic: "Countries", done: true, last_attempt: "2026-09-01T10:00:00Z" },
              { id: 8, unit_code: "A1_U1", unit_title: "Hello!", unit_order: 1, level: "A1", exercise_type: "matching", topic: "Nationalities", done: false, last_attempt: null },
            ],
          }),
    );
    const { screen, fireEvent } = await import("@testing-library/react");
    const { Routes, Route } = await import("react-router-dom");
    const { default: PracticeSkill } = await import("../pages/dashboard/practice/PracticeSkill");
    render(
      <MemoryRouter initialEntries={["/dashboard/practice/vocabulary"]}>
        <Routes>
          <Route path="/dashboard/practice/vocabulary" element={<PracticeSkill skill="vocabulary" />} />
          <Route path="/practice/vocabulary/exercises" element={<p>exercises page</p>} />
          <Route path="/dashboard/practice" element={<p>practice hub</p>} />
        </Routes>
      </MemoryRouter>,
    );

    // A gaveta do nível diz quantos estão feitos e abre no nível que ainda tem
    // exercícios por fazer.
    const level = await screen.findByRole("button", { name: /A1/ });
    expect(level).toHaveAttribute("aria-expanded", "true");
    expect(level).toHaveTextContent("1 of 2 done");
    // A unidade tem o nome do roadmap, com o número.
    expect(screen.getByRole("heading", { name: "Unit 1 — Hello!" })).toBeInTheDocument();
    // Dentro da unidade, um grupo por formato, pela ordem de BANK_TYPE_ORDER.
    const formats = screen.getAllByRole("heading", { level: 4 }).map((node) => node.textContent);
    expect(formats).toEqual(["Choose the right option", "Match the pairs"]);

    // Fechada a gaveta, os exercícios saem do ecrã.
    fireEvent.click(level);
    expect(level).toHaveAttribute("aria-expanded", "false");
    expect(screen.queryByRole("button", { name: /Nationalities/ })).toBeNull();

    fireEvent.click(level);
    fireEvent.click(screen.getByRole("button", { name: /Nationalities/ }));
    expect(await screen.findByText("exercises page")).toBeInTheDocument();
  });

  it("the X goes back to Practice", async () => {
    mockFetch.mockImplementation((url: string) =>
      url === "/api/auth/me/" ? reply({ active_variant: "UK" }) : reply({ exercises: [] }),
    );
    const { screen, fireEvent } = await import("@testing-library/react");
    const { Routes, Route } = await import("react-router-dom");
    const { default: PracticeSkill } = await import("../pages/dashboard/practice/PracticeSkill");
    render(
      <MemoryRouter initialEntries={["/dashboard/practice/writing"]}>
        <Routes>
          <Route path="/dashboard/practice/writing" element={<PracticeSkill skill="writing" />} />
          <Route path="/dashboard/practice" element={<p>practice hub</p>} />
        </Routes>
      </MemoryRouter>,
    );
    fireEvent.click(await screen.findByRole("button", { name: "Back to practice" }));
    expect(await screen.findByText("practice hub")).toBeInTheDocument();
  });
});
