/**
 * src/tests/kpis_and_i18n.test.ts
 *
 * Testes da duração do exame e da escala Cambridge, da formatação do tempo
 * de estudo e da completude das traduções (cinco línguas por chave, sem
 * línguas removidas, sem chaves repetidas entre ficheiros).
 */

import { describe, it, expect } from "vitest";
import {
  MODULE_DURATIONS,
  MODULE_ORDER,
  getModuleDuration,
  getTotalExamDuration,
  formatExamDuration,
} from "../lib/examDurations";
import { formatStudyTime } from "../hooks/dashboard/profile/useMetrics";
// As áreas de trás da autenticação (roadmap, perfil, Practice, conversas,
// provas) entram no `translations` quando o i18n/appTranslations.ts é
// carregado — na aplicação, pelo lazy() de App.tsx. Este import faz o mesmo
// aqui, para o que se verifica abaixo abranger todas as chaves.
//
// Quem confere que nada do que corre antes do login depende dessas áreas é o
// tests/i18nBoundary.test.ts.
import "../i18n/appTranslations";
import { translations } from "../i18n/translations";
import type { SupportedLanguage } from "../i18n/language";

/* ─── examDurations ──────────────────────────────────────────────────────────── */

describe("getModuleDuration", () => {
  it("returns the real duration for a known module/level pair", () => {
    expect(getModuleDuration("listening", "C2")).toBe(40);
    expect(getModuleDuration("reading_use_of_english", "C2")).toBe(90);
  });

  it("falls back to 40 for an unknown module", () => {
    expect(getModuleDuration("unknown_module", "C2")).toBe(40);
  });
});

describe("getTotalExamDuration", () => {
  it("sums all 4 modules for each level (verified against the backend table)", () => {
    // Totais esperados, somando listening + reading_use_of_english + writing
    // + speaking de MODULE_DURATIONS. A tabela tem de ser idêntica a
    // MODULE_DURATIONS em api/selectors/exam/exam.py (backend).
    // A1: 30+30+20+10=90 · A2: 30+40+30+10=110 · B1: 30+45+45+12=132
    // B2: 40+75+80+14=209 · C1: 40+90+90+15=235 · C2: 40+90+90+16=236
    expect(getTotalExamDuration("A1")).toBe(90);
    expect(getTotalExamDuration("A2")).toBe(110);
    expect(getTotalExamDuration("B1")).toBe(132);
    expect(getTotalExamDuration("B2")).toBe(209);
    expect(getTotalExamDuration("C1")).toBe(235);
    expect(getTotalExamDuration("C2")).toBe(236);
  });

  it("matches the sum of MODULE_DURATIONS for every module in MODULE_ORDER", () => {
    for (const level of ["A1", "A2", "B1", "B2", "C1", "C2"]) {
      const expected = MODULE_ORDER.reduce(
        (sum, mod) => sum + MODULE_DURATIONS[mod][level],
        0,
      );
      expect(getTotalExamDuration(level)).toBe(expected);
    }
  });
});

describe("formatExamDuration", () => {
  it("never shows a leading 0h — only minutes below 1 hour", () => {
    expect(formatExamDuration(45)).toBe("45m");
    expect(formatExamDuration(0)).toBe("0m");
  });

  it("shows only hours when there are no leftover minutes", () => {
    expect(formatExamDuration(120)).toBe("2h");
  });

  it("shows both hours and minutes otherwise", () => {
    expect(formatExamDuration(115)).toBe("1h 55m");
    expect(formatExamDuration(235)).toBe("3h 55m");
  });

  it("never uses a '~' prefix (exact sum, not an estimate)", () => {
    expect(formatExamDuration(182)).not.toContain("~");
  });
});

/* ─── formatStudyTime (useMetrics) ───────────────────────────────────────────── */

describe("formatStudyTime", () => {
  it("shows only minutes below 1 hour", () => {
    expect(formatStudyTime(90)).toBe("1m"); // 90s = 1m (arredondado por baixo)
    expect(formatStudyTime(3599)).toBe("59m");
  });

  it("shows only hours when there are no leftover minutes", () => {
    expect(formatStudyTime(3600)).toBe("1h");
    expect(formatStudyTime(7200)).toBe("2h");
  });

  it("shows both hours and minutes otherwise", () => {
    expect(formatStudyTime(3660)).toBe("1h 1m");
    expect(formatStudyTime(5400)).toBe("1h 30m");
  });

  it("handles zero without crashing", () => {
    expect(formatStudyTime(0)).toBe("0m");
  });
});

/* ─── Completude das traduções ───────────────────────────────────────────────── */

describe("translations completeness", () => {
  const REQUIRED_LANGUAGES: SupportedLanguage[] = ["en-GB", "en-US", "pt-PT", "pt-BR", "es"];
  const REMOVED_LANGUAGES = ["fr", "de", "it"];

  it("every key has all 5 required languages, non-empty", () => {
    const missing: string[] = [];

    for (const [key, entry] of Object.entries(translations)) {
      for (const lang of REQUIRED_LANGUAGES) {
        const value = (entry as Record<string, string>)[lang];
        if (!value || value.trim() === "") {
          missing.push(`${key}.${lang}`);
        }
      }
    }

    expect(missing).toEqual([]);
  });

  it("no key still has a removed language (fr/de/it)", () => {
    const leftovers: string[] = [];

    for (const [key, entry] of Object.entries(translations)) {
      for (const lang of REMOVED_LANGUAGES) {
        if (Object.prototype.hasOwnProperty.call(entry, lang)) {
          leftovers.push(`${key}.${lang}`);
        }
      }
    }

    expect(leftovers).toEqual([]);
  });

  it("has a substantial number of entries (sanity check against an empty/broken file)", () => {
    // Contagem mínima, para detectar ficheiros de traduções vazios ou perdidos.
    expect(Object.keys(translations).length).toBeGreaterThan(300);
  });

  it("no key is defined in more than one area file", () => {
    // translations.ts junta as áreas com spread: uma chave repetida
    // substituiria a anterior sem erro.
    const modules = import.meta.glob<Record<string, Record<string, unknown>>>(
      [
        "../i18n/**/*.ts",
        "!../i18n/translations.ts",
        "!../i18n/appTranslations.ts",
        "!../i18n/language.ts",
        "!../i18n/translate.ts",
      ],
      { eager: true },
    );
    const seen = new Map<string, string>();
    const repeated: string[] = [];
    for (const [file, mod] of Object.entries(modules)) {
      for (const exported of Object.values(mod)) {
        if (typeof exported !== "object" || exported === null) continue;
        for (const key of Object.keys(exported)) {
          const previous = seen.get(key);
          if (previous) repeated.push(`${key}: ${previous}, ${file}`);
          else seen.set(key, file);
        }
      }
    }
    expect(repeated).toEqual([]);
  });

  it("includes sample keys of the profile metrics and data sections", () => {
    const sampleKeys = [
      "dayStreak",
      "studyTime",
      "averageAccuracy",
      "timeToLevelUp",
      "milestones",
      "levelExams",
      "progressChecks",
      "deleteAccount",
      "exportData",
    ];
    for (const key of sampleKeys) {
      expect(translations).toHaveProperty(key);
    }
  });
});
