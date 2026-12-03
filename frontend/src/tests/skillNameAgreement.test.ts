/**
 * src/tests/skillNameAgreement.test.ts
 *
 * Fixa a concordância das frases que falam de um step com o nome dele
 * ("Introdução concluída", "Vocabulário concluído"): o género de cada nome,
 * a existência das duas formas de cada frase nas cinco línguas, e o que
 * `agreeingKey` escolhe.
 */
import { describe, it, expect } from "vitest";
import { skillNameTranslations } from "../i18n/common/skills";
import { agreeingKey, skillNameGender } from "../lib/skillGender";
import { lessonTranslations } from "../i18n/chat/lesson/lesson";

/** Bases das frases que concordam com o nome do step. */
const AGREEING_KEYS = ["stepStatusCompleted", "stepStatusLocked", "stepCompleteSubtitle"];

/** Línguas da interface. */
const LANGUAGES = ["en-GB", "en-US", "pt-PT", "pt-BR", "es"] as const;

describe("género dos nomes das competências", () => {
  it("todos os nomes têm género registado, e nenhum género sobra", () => {
    expect(Object.keys(skillNameGender).sort()).toEqual(Object.keys(skillNameTranslations).sort());
  });

  it("só o vocabulário e o exame de nível são masculinos", () => {
    const masculine = Object.entries(skillNameGender)
      .filter(([, gender]) => gender === "m")
      .map(([key]) => key)
      .sort();
    expect(masculine).toEqual(["levelExamSuffix", "vocabulary"]);
  });
});

describe("agreeingKey", () => {
  it("escolhe a forma feminina para um nome feminino", () => {
    expect(agreeingKey("stepCompleteSubtitle", "lessonIntro")).toBe("stepCompleteSubtitleFeminine");
    expect(agreeingKey("stepStatusLocked", "reading")).toBe("stepStatusLockedFeminine");
  });

  it("deixa a forma masculina no nome masculino e sem nome", () => {
    expect(agreeingKey("stepCompleteSubtitle", "vocabulary")).toBe("stepCompleteSubtitle");
    expect(agreeingKey("stepCompleteSubtitle", null)).toBe("stepCompleteSubtitle");
    expect(agreeingKey("stepCompleteSubtitle", "umStepQueNaoExiste")).toBe("stepCompleteSubtitle");
  });
});

describe("as duas formas de cada frase", () => {
  it("existem nas cinco línguas", () => {
    for (const base of AGREEING_KEYS) {
      for (const key of [base, `${base}Feminine`]) {
        for (const language of LANGUAGES) {
          expect(lessonTranslations[key]?.[language], `${key}.${language}`).toBeTruthy();
        }
      }
    }
  });

  it("o inglês não distingue as duas formas", () => {
    for (const base of AGREEING_KEYS) {
      for (const language of ["en-GB", "en-US"] as const) {
        expect(lessonTranslations[`${base}Feminine`][language]).toBe(lessonTranslations[base][language]);
      }
    }
  });
});

describe("a frase de conclusão do step", () => {
  /** A frase como o modal a desenha, para um step e uma língua. */
  const subtitle = (labelKey: string, language: (typeof LANGUAGES)[number]) =>
    lessonTranslations[agreeingKey("stepCompleteSubtitle", labelKey)][language].replace(
      "{step}",
      skillNameTranslations[labelKey][language],
    );

  it("concorda com o nome do step em português", () => {
    expect(subtitle("lessonIntro", "pt-PT")).toBe("Introdução concluída");
    expect(subtitle("vocabulary", "pt-PT")).toBe("Vocabulário concluído");
    expect(subtitle("listening", "pt-PT")).toBe("Compreensão oral concluída");
    expect(subtitle("writing", "pt-BR")).toBe("Escrita concluída");
  });

  it("concorda também em espanhol, e o inglês fica igual", () => {
    expect(subtitle("reading", "es")).toBe("Lectura completada");
    expect(subtitle("vocabulary", "es")).toBe("Vocabulario completado");
    expect(subtitle("lessonIntro", "en-GB")).toBe("Introduction complete");
  });

  it("nenhum step da lição fica com a forma errada em pt-PT", () => {
    const steps = ["lessonIntro", "vocabulary", "grammar", "reading", "listening", "speaking", "writing"];
    for (const step of steps) {
      const expected = skillNameGender[step] === "f" ? "concluída" : "concluído";
      expect(subtitle(step, "pt-PT").endsWith(expected), step).toBe(true);
    }
  });
});
