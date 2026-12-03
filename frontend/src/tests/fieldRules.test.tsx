/**
 * src/tests/fieldRules.test.tsx
 *
 * Regras dos campos de formulário (lib/passwordRules.ts) e a lista de
 * requisitos que os campos mostram (components/common/FieldRequirements.tsx).
 *
 * O que importa nestes testes: o requisito que o browser verifica é o
 * comprimento, a força é conselho à parte, e a lista desaparece quando deixa
 * de ser ajuda.
 */
import { afterEach, describe, expect, it } from "vitest";
import { render, screen, cleanup } from "@testing-library/react";
import React from "react";
import {
  passwordMeetsRules,
  passwordRequirements,
  passwordRuleErrorKey,
  passwordStrength,
  usernameRequirements,
} from "../lib/passwordRules";
import { FieldHint, FieldRequirements } from "../components/common/FieldRequirements";

describe("passwordRules", () => {
  it("requires eight characters, not only digits and no words from the app", () => {
    expect(passwordMeetsRules("")).toBe(false);
    expect(passwordMeetsRules("Abcde1!")).toBe(false);
    expect(passwordMeetsRules("chuva janela verde")).toBe(true);
    expect(passwordMeetsRules("  espaços  ")).toBe(true);
  });

  it("refuses here the three rules the server refuses, and lets the rest through", () => {
    // Só algarismos e palavras do contexto chegavam ao servidor e voltavam
    // como erro do pedido; são as duas regras que o browser consegue aplicar.
    expect(passwordMeetsRules("12345678")).toBe(false);
    expect(passwordMeetsRules("anglobot")).toBe(false);
    // A comparação é a do servidor: ignora maiúsculas, acentos e o que está à
    // volta da palavra (api/core/password_validation.py).
    expect(passwordMeetsRules("euFaloInglêsBem")).toBe(false);
    expect(passwordMeetsRules("MeuANGLObot!")).toBe(false);
    // Uma password comum ou parecida com os dados da conta passa aqui: essas
    // duas regras continuam a ser do servidor, e estão escritas na nota.
    expect(passwordMeetsRules("qwertyuiop")).toBe(true);
  });

  it("blocks submission with the message of the rule that is not met", () => {
    expect(passwordRuleErrorKey("short")).toBe("passwordMinLength");
    expect(passwordRuleErrorKey("12345678")).toBe("passwordEntirelyNumeric");
    expect(passwordRuleErrorKey("anglobot123")).toBe("passwordContextWord");
    expect(passwordRuleErrorKey("longo o suficiente")).toBeUndefined();
  });

  it("marks each requirement separately", () => {
    expect(passwordRequirements("").map((rule) => rule.met)).toEqual([false, true, true]);
    expect(passwordRequirements("oitochar").map((rule) => rule.met)).toEqual([true, true, true]);
    expect(passwordRequirements("12345678").map((rule) => rule.met)).toEqual([true, false, true]);
    expect(passwordRequirements("anglobot").map((rule) => rule.met)).toEqual([true, true, false]);
  });

  it("scores strength as advice, above what is required", () => {
    expect(passwordStrength("").score).toBe(0);
    expect(passwordStrength("anglobot").labelKey).toBe("pwStrengthWeak");
    expect(passwordStrength("chuva janela").labelKey).toBe("pwStrengthFair");
    expect(passwordStrength("Chuva janela1").labelKey).toBe("pwStrengthGood");
    expect(passwordStrength("Chuva janela verde1").labelKey).toBe("pwStrengthStrong");
  });

  it("checks the username length and the characters allowed", () => {
    const rules = (value: string) => usernameRequirements(value).map((rule) => rule.met);
    expect(rules("ab")).toEqual([false, true]);
    expect(rules("anna.silva")).toEqual([true, true]);
    expect(rules("anna silva")).toEqual([true, false]);
    expect(rules("a".repeat(31))).toEqual([false, true]);
  });
});

describe("FieldRequirements", () => {
  afterEach(cleanup);

  it("shows the rules while the field is in use and hides them once they are met", () => {
    const { rerender } = render(
      <FieldRequirements rules={passwordRequirements("abc")} show />,
    );
    // Três regras: comprimento, nem só algarismos, sem palavras do contexto.
    expect(screen.getAllByRole("listitem")).toHaveLength(3);

    // "anglobot" tem oito caracteres e não é só algarismos, mas é uma palavra
    // do contexto: a lista fica, porque a regra que falta é essa.
    rerender(<FieldRequirements rules={passwordRequirements("anglobot")} show />);
    expect(screen.queryAllByRole("listitem")).toHaveLength(3);

    rerender(<FieldRequirements rules={passwordRequirements("Chuva23Lenta")} show />);
    expect(screen.queryAllByRole("listitem")).toHaveLength(0);
  });

  it("writes the rules the browser cannot check as a note, without a tick", () => {
    render(
      <FieldRequirements rules={passwordRequirements("abc")} show note="Common ones are refused." />,
    );
    const note = screen.getByText("Common ones are refused.");
    expect(note).toBeInTheDocument();
    // Fora da lista: um item que nunca fica verde lê-se como regra por cumprir.
    expect(note.closest("li")).toBeNull();
  });

  it("shows nothing before the field is used", () => {
    render(<FieldRequirements rules={passwordRequirements("")} show={false} />);
    expect(screen.queryAllByRole("listitem")).toHaveLength(0);
  });
});

describe("FieldHint", () => {
  afterEach(cleanup);

  it("the error replaces the hint, so the field never shows both", () => {
    render(<FieldHint hint="Min. 8 characters" error="Password is required." />);
    expect(screen.getByText("Password is required.")).toBeInTheDocument();
    expect(screen.queryByText("Min. 8 characters")).toBeNull();
  });
});
