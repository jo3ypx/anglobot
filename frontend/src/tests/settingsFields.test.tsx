/**
 * src/tests/settingsFields.test.tsx
 *
 * Os erros das definições ligados aos campos: o campo de
 * password com erro tem aria-invalid e aponta para a mensagem e para a lista
 * de requisitos; a linha de erro geral é anunciada.
 */
import { afterEach, describe, expect, it } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import React from "react";
import { PasswordField } from "../components/dashboard/profile/settings/PasswordField";
import { SettingsErrorRow } from "../components/dashboard/profile/settings/SettingsErrorRow";

describe("campos das definições", () => {
  afterEach(cleanup);

  it("o erro fica ligado ao campo, com a lista de requisitos", () => {
    render(
      <PasswordField
        value=""
        onChange={() => {}}
        visible={false}
        onToggleVisible={() => {}}
        placeholder="New password"
        autoComplete="new-password"
        error="Too short"
        describedBy="rules"
      />,
    );
    const input = screen.getByLabelText("New password");
    expect(input.getAttribute("aria-invalid")).toBe("true");
    const [errorId, rules] = (input.getAttribute("aria-describedby") ?? "").split(" ");
    expect(document.getElementById(errorId)?.textContent).toBe("Too short");
    expect(rules).toBe("rules");
  });

  it("sem erro, só a lista de requisitos", () => {
    render(
      <PasswordField
        value=""
        onChange={() => {}}
        visible
        onToggleVisible={() => {}}
        placeholder="New password"
        autoComplete="new-password"
        describedBy="rules"
      />,
    );
    const input = screen.getByLabelText("New password");
    expect(input.getAttribute("aria-invalid")).toBe("false");
    expect(input.getAttribute("aria-describedby")).toBe("rules");
  });

  it("a linha de erro geral é anunciada", () => {
    render(<SettingsErrorRow message="Something went wrong" id="general" />);
    expect(screen.getByRole("alert").textContent).toContain("Something went wrong");
  });
});
