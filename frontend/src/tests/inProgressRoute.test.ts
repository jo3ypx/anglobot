/**
 * src/tests/inProgressRoute.test.ts
 *
 * O aviso do browser antes de sair só nas rotas com trabalho em curso
 * (lib/inProgressRoute.ts).
 */
import { describe, expect, it } from "vitest";
import { isInProgressRoute } from "../lib/inProgressRoute";

describe("rotas com trabalho em curso", () => {
  it("as lições, as avaliações, o onboarding e o Practice em aula", () => {
    for (const path of ["/onboarding/name", "/lesson/A1_U1/vocabulary", "/progress-check/A1_U1", "/level-exam/B1",
      "/practice/free-talk", "/practice/grammar/exercises"]) {
      expect(isInProgressRoute(path)).toBe(true);
    }
  });

  it("o roadmap, as páginas do Practice no dashboard e o perfil não avisam", () => {
    for (const path of ["/dashboard/lessons", "/dashboard/practice", "/dashboard/practice/grammar", "/dashboard/profile"]) {
      expect(isInProgressRoute(path)).toBe(false);
    }
  });

  it("o free talk aberto pelo cartão do Practice também avisa", () => {
    // O cartão *Chat Freely* escreve este URL com `history.pushState` e abre o
    // chat por cima da grelha; a conversa perde-se com um refresh tal como em
    // `/practice/free-talk`.
    expect(isInProgressRoute("/dashboard/practice/free-talk")).toBe(true);
  });
});
