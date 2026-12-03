/**
 * src/tests/countdown.test.ts
 *
 * Fixa o formato de lib/countdown.ts:formatCountdown.
 */
import { describe, it, expect } from "vitest";
import { formatCountdown } from "../lib/countdown";

/** Um segundo em milissegundos, a unidade que o formatCountdown recebe. */
const SECOND = 1000;
/** Um minuto em milissegundos. */
const MINUTE = 60 * SECOND;
/** Uma hora em milissegundos. */
const HOUR = 60 * MINUTE;
/** Um dia em milissegundos. */
const DAY = 24 * HOUR;

describe("formatCountdown", () => {
  it("com pelo menos um dia: dias, horas e minutos", () => {
    expect(formatCountdown(2 * DAY + 3 * HOUR + 15 * MINUTE + 30 * SECOND)).toBe("2d 3h 15m");
  });
  it("com pelo menos uma hora: horas e minutos", () => {
    expect(formatCountdown(3 * HOUR + 15 * MINUTE + 30 * SECOND)).toBe("3h 15m");
  });
  it("abaixo de uma hora: minutos e segundos", () => {
    expect(formatCountdown(15 * MINUTE + 30 * SECOND)).toBe("15m 30s");
    expect(formatCountdown(999)).toBe("0m 0s");
  });
});
