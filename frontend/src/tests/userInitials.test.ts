/**
 * src/tests/userInitials.test.ts
 *
 * Fixa as regras de lib/userInitials.ts:getUserInitials.
 */
import { describe, it, expect } from "vitest";
import { getUserInitials } from "../lib/userInitials";

describe("getUserInitials", () => {
  it("primeiro e último nome", () => {
    expect(getUserInitials("ana", "silva")).toBe("AS");
  });
  it("sem último nome, só a inicial do primeiro", () => {
    expect(getUserInitials("Ana", "")).toBe("A");
    expect(getUserInitials("Ana", null)).toBe("A");
    expect(getUserInitials("  Ana ", "   ")).toBe("A");
  });
  it("sem nomes, a inicial do username", () => {
    expect(getUserInitials("", "", "joao_p")).toBe("J");
  });
  it("letras acentuadas", () => {
    expect(getUserInitials("élio", "Órfão")).toBe("ÉÓ");
  });
  it("sem nada, texto vazio", () => {
    expect(getUserInitials(null, undefined, "")).toBe("");
  });
});
