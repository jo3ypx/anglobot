/**
 * src/tests/profileRules.test.ts
 *
 * As regras do perfil conferidas no browser: o ficheiro do avatar
 * (lib/avatarFile.ts), o mínimo de interesses (lib/interestsRule.ts) e o erro
 * `interests_too_few` do servidor (lib/apiErrors.ts).
 */
import { describe, expect, it } from "vitest";
import { AVATAR_MAX_BYTES, avatarFileProblem } from "../lib/avatarFile";
import { interestsMissing, interestsMissingText } from "../lib/interestsRule";
import { fieldErrorKey } from "../lib/apiErrors";
import { translateTo } from "../i18n/translate";

/** Traduz uma chave em português europeu, a língua em que as asserções estão escritas. */
const t = (key: string) => translateTo("pt-PT", key);

describe("avatar", () => {
  it("aceita os quatro tipos até 2 MB", () => {
    for (const type of ["image/jpeg", "image/png", "image/webp", "image/gif"]) {
      expect(avatarFileProblem({ type, size: AVATAR_MAX_BYTES })).toBeNull();
    }
  });

  it("recusa outro tipo e mais de 2 MB", () => {
    expect(avatarFileProblem({ type: "image/svg+xml", size: 10 })).toBe("avatarWrongType");
    expect(avatarFileProblem({ type: "image/png", size: AVATAR_MAX_BYTES + 1 })).toBe("avatarTooLarge");
  });
});

describe("interesses", () => {
  it("diz quantos faltam até 2", () => {
    expect(interestsMissing(0)).toBe(2);
    expect(interestsMissingText(0, t)).toBe("Escolhe pelo menos 2 interesses - faltam 2");
    expect(interestsMissingText(1, t)).toBe("Escolhe pelo menos 2 interesses - falta 1");
    expect(interestsMissingText(2, t)).toBe("");
  });

  it("traduz o erro do servidor", () => {
    expect(fieldErrorKey({ extra: { field_codes: { interests: ["interests_too_few"] } } }, "interests")).toBe(
      "interestsTooFew",
    );
  });
});
