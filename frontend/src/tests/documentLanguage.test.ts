/**
 * src/tests/documentLanguage.test.ts
 *
 * O `<html lang>` segue a língua activa da interface (i18n/language.ts), incluindo
 * o inglês durante uma avaliação e a variante do inglês.
 */
import { afterEach, describe, expect, it } from "vitest";
import {
  setAssessmentEnglishLock,
  setLearningVariant,
  setOnboardingLanguage,
  setProfileLanguage,
} from "../i18n/language";

describe("língua do documento", () => {
  afterEach(() => {
    setAssessmentEnglishLock(false);
    setOnboardingLanguage(null);
    setProfileLanguage(null);
    setLearningVariant(null);
  });

  it("segue a língua da interface", () => {
    setProfileLanguage("pt-PT");
    expect(document.documentElement.lang).toBe("pt-PT");
    setProfileLanguage("es");
    expect(document.documentElement.lang).toBe("es");
  });

  it("passa a inglês durante uma avaliação e volta no fim", () => {
    setProfileLanguage("pt-BR");
    setLearningVariant("US");
    setAssessmentEnglishLock(true);
    expect(document.documentElement.lang).toBe("en-US");
    setAssessmentEnglishLock(false);
    expect(document.documentElement.lang).toBe("pt-BR");
  });
});

describe("título do separador", () => {
  it("diz a página", async () => {
    const { pageTitleFor } = await import("../lib/pageTitle");
    const t = (key: string) => key;
    expect(pageTitleFor("/dashboard/profile", t)).toBe("profile");
    expect(pageTitleFor("/dashboard/practice/saved", t)).toBe("savedCardTitle");
    expect(pageTitleFor("/lesson/A1_U1/vocabulary", t)).toBe("vocabulary");
    expect(pageTitleFor("/level-exam/B1", t)).toBe("pageTitleLevelExam");
    expect(pageTitleFor("/practice/grammar/exercises", t)).toBe("myGrammar — pageTitlePracticeExercises");
    expect(pageTitleFor("/login", t)).toBe("pageTitleLogin");
  });
});
