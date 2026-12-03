/**
 * src/tests/apiErrors.test.ts
 *
 * Fixa a escolha do texto dos erros da API (lib/apiErrors.ts): códigos com
 * chave própria, mensagem genérica para os restantes, códigos de validação
 * por campo e leitura de corpos que não são JSON.
 */
import { describe, it, expect } from "vitest";
import { apiErrorKey, fieldErrorKey, readApiError } from "../lib/apiErrors";

describe("apiErrorKey", () => {
  it("usa a chave do código quando existe", () => {
    expect(apiErrorKey("captcha_failed", "networkError")).toBe("captchaFailed");
    expect(apiErrorKey("incorrect_password", "accountDeletionFailed")).toBe("currentPasswordIncorrect");
  });
  it("usa a mensagem genérica com código desconhecido ou em falta", () => {
    expect(apiErrorKey("internal_error", "passwordChangeFailed")).toBe("passwordChangeFailed");
    expect(apiErrorKey(undefined, "networkError")).toBe("networkError");
  });
});

describe("fieldErrorKey", () => {
  it("devolve a chave do primeiro código conhecido do campo", () => {
    const body = { code: "validation_error", extra: { field_codes: { password: ["unknown_code", "password_too_common"] } } };
    expect(fieldErrorKey(body, "password")).toBe("passwordTooCommon");
  });
  it("aceita um código único em vez de uma lista", () => {
    const body = { extra: { field_codes: { confirm_password: "password_mismatch" } } };
    expect(fieldErrorKey(body, "confirm_password")).toBe("passwordsDoNotMatch");
  });
  it("devolve null sem erro no campo ou sem chave para o código", () => {
    const body = { extra: { field_codes: { email: ["something_else"] } } };
    expect(fieldErrorKey(body, "email")).toBe(null);
    expect(fieldErrorKey(body, "password")).toBe(null);
    expect(fieldErrorKey({}, "email")).toBe(null);
  });
});

describe("readApiError", () => {
  it("lê o corpo JSON do erro", async () => {
    const res = new Response(JSON.stringify({ message: "x", code: "throttled", extra: {} }), { status: 429 });
    expect((await readApiError(res)).code).toBe("throttled");
  });
  it("devolve um objecto vazio quando o corpo não é JSON", async () => {
    const res = new Response("<html>Locked</html>", { status: 429 });
    expect(await readApiError(res)).toEqual({});
  });
});
