/**
 * src/tests/chatHeaderState.test.ts
 *
 * Fixa o comportamento das funções puras de
 * components/chat/chatHeaderState.ts: título, barra de progresso, botão de
 * saída e temporizador do cabeçalho do chat em cada modo.
 */
import { describe, it, expect } from "vitest";
import {
  canExitFromHeader,
  chatHeaderTitle,
  practiceTitleParts,
  selectHeaderTimer,
  shouldShowHeaderProgress,
} from "../components/chat/chatHeaderState";

/** Estado de partida do cabeçalho: fora de avaliação e fora de lição. */
const base = {
  isExamMode: false,
  examStep: "idle" as const,
  isAssessmentMode: false,
  testStarted: false,
  isLessonMode: false,
  headerMode: "free-talk" as const,
  lessonStarted: false,
};

describe("shouldShowHeaderProgress", () => {
  it("no exame, só durante os exercícios", () => {
    expect(shouldShowHeaderProgress({ ...base, isExamMode: true, headerMode: "exam", examStep: "confirm" })).toBe(false);
    expect(shouldShowHeaderProgress({ ...base, isExamMode: true, headerMode: "exam", examStep: "exercises" })).toBe(true);
  });

  it("no placement, depois de começar o teste", () => {
    expect(shouldShowHeaderProgress({ ...base, isAssessmentMode: true, headerMode: "assessment" })).toBe(false);
    expect(shouldShowHeaderProgress({ ...base, isAssessmentMode: true, headerMode: "assessment", testStarted: true })).toBe(true);
  });

  it("no Progress Check, depois de lessonStarted", () => {
    expect(shouldShowHeaderProgress({ ...base, headerMode: "progress_check", lessonStarted: true })).toBe(true);
    expect(shouldShowHeaderProgress({ ...base, headerMode: "progress_check" })).toBe(false);
  });

  it("na lição, nunca no cabeçalho (o progresso vai para a barra dos steps)", () => {
    expect(shouldShowHeaderProgress({ ...base, isLessonMode: true, headerMode: "lesson", lessonStarted: true })).toBe(false);
    expect(shouldShowHeaderProgress({ ...base, isLessonMode: true, headerMode: "lesson" })).toBe(false);
  });

  it("no free talk, nunca", () => {
    expect(shouldShowHeaderProgress({ ...base, lessonStarted: true, testStarted: true })).toBe(false);
  });
});

describe("canExitFromHeader", () => {
  it("existe na lição, exame, Progress Check e free talk", () => {
    for (const mode of ["lesson", "exam", "progress_check", "free-talk"] as const) {
      expect(canExitFromHeader(mode, false)).toBe(true);
    }
  });

  it("não existe no placement nem com o resultado de uma avaliação no ecrã", () => {
    expect(canExitFromHeader("assessment", false)).toBe(false);
    expect(canExitFromHeader("exam", true)).toBe(false);
    // O Progress Check tem o mesmo modal de resultado e a mesma saída única:
    // o X ao lado dele seria uma segunda saída, que não sai do ecrã inteiro
    // nem apaga o marcador de resultado pendente.
    expect(canExitFromHeader("progress_check", true)).toBe(false);
    expect(canExitFromHeader("lesson", true)).toBe(true);
    expect(canExitFromHeader("free-talk", true)).toBe(true);
  });
});

describe("selectHeaderTimer", () => {
  const exam = { timerSeconds: 10, timerTotal: 100, timerProgress: 90 };
  const pc = { timerSeconds: 20, timerTotal: 200, timerProgress: 80 };
  const placement = { timerSeconds: 30, timerTotal: 300, timerProgress: 70 };
  const timers = {
    isExamMode: false,
    examStep: "idle" as const,
    examTimer: exam,
    isProgressCheck: false,
    pcStep: "idle" as const,
    pcTimer: pc,
    isAssessmentMode: false,
    testStarted: false,
    placementTimer: placement,
  };

  it("exame fora dos exercícios: só o total", () => {
    expect(selectHeaderTimer({ ...timers, isExamMode: true, examStep: "confirm" })).toEqual({
      seconds: undefined,
      total: 100,
      progress: undefined,
    });
  });

  it("exame durante os exercícios", () => {
    expect(selectHeaderTimer({ ...timers, isExamMode: true, examStep: "exercises" })).toEqual({
      seconds: 10,
      total: 100,
      progress: 90,
    });
  });

  it("Progress Check durante os exercícios", () => {
    expect(selectHeaderTimer({ ...timers, isProgressCheck: true, pcStep: "exercises" })).toEqual({
      seconds: 20,
      total: 200,
      progress: 80,
    });
  });

  it("placement antes e depois de começar", () => {
    expect(selectHeaderTimer({ ...timers, isAssessmentMode: true })).toEqual({
      seconds: undefined,
      total: 300,
      progress: undefined,
    });
    expect(selectHeaderTimer({ ...timers, isAssessmentMode: true, testStarted: true })).toEqual({
      seconds: 30,
      total: 300,
      progress: 70,
    });
  });

  it("free talk: sem temporizador", () => {
    expect(selectHeaderTimer(timers)).toEqual({ seconds: undefined, total: undefined, progress: undefined });
  });
});

describe("chatHeaderTitle", () => {
  // `t` de teste: devolve a chave entre parêntesis rectos.
  const t = (key: string) => `[${key}]`;
  const titleBase = {
    headerMode: "lesson" as const,
    locationLessonName: null,
    level: null,
    isFreeTalk: false,
    isPracticeMode: false,
    t,
  };

  it("placement e exame usam as chaves próprias", () => {
    expect(chatHeaderTitle({ ...titleBase, headerMode: "assessment" })).toBe("[placementChatTitle]");
    expect(chatHeaderTitle({ ...titleBase, headerMode: "exam", level: "B2" })).toBe("B2 [levelExamSuffix]");
    expect(chatHeaderTitle({ ...titleBase, headerMode: "exam" })).toBe("[levelExamSuffix]");
  });
  it("no Progress Check troca o sufixo pela tradução", () => {
    expect(
      chatHeaderTitle({ ...titleBase, headerMode: "progress_check", locationLessonName: "Travel — Progress Check" }),
    ).toBe("Travel — [progressCheck]");
    expect(chatHeaderTitle({ ...titleBase, headerMode: "progress_check" })).toBe("[progressCheck]");
  });
  it("na lição e no free talk usa o nome recebido ou o título por omissão", () => {
    expect(chatHeaderTitle({ ...titleBase, locationLessonName: "All about me" })).toBe("All about me");
    expect(chatHeaderTitle(titleBase)).toBe("[newLessonChatTitle]");
    expect(chatHeaderTitle({ ...titleBase, headerMode: "free-talk", isFreeTalk: true })).toBe("[freeTalkChatTitle]");
  });
  it("no modo prática acrescenta o prefixo", () => {
    expect(chatHeaderTitle({ ...titleBase, isPracticeMode: true, locationLessonName: "phrasal verbs" })).toBe(
      "[practiceChatTitle]",
    );
  });
});

describe("practiceTitleParts", () => {
  // `t` com o texto real de practiceChatTitle: o corte sai do marcador {name}.
  const t = (key: string) => (key === "practiceChatTitle" ? "Practice: {name}" : `[${key}]`);
  const titleBase = {
    headerMode: "free-talk" as const,
    locationLessonName: null,
    level: null,
    isFreeTalk: true,
    isPracticeMode: true,
    t,
  };

  // "act" também está dentro de "Practice": o corte tem de sair do marcador e
  // não da primeira ocorrência do que está a ser praticado.
  it("parte o título no que está a ser praticado", () => {
    expect(practiceTitleParts({ ...titleBase, locationLessonName: "act" })).toEqual({
      prefix: "Practice: ",
      practised: "act",
      suffix: "",
    });
  });
  it("as três partes voltam a dar o chatHeaderTitle", () => {
    for (const name of ["act", "phrasal verbs", "Practice"]) {
      const params = { ...titleBase, locationLessonName: name };
      const parts = practiceTitleParts(params)!;
      expect(parts.prefix + parts.practised + parts.suffix).toBe(chatHeaderTitle(params));
    }
  });
  it("sem nome, destaca o título por omissão do free talk", () => {
    expect(practiceTitleParts(titleBase)).toEqual({
      prefix: "Practice: ",
      practised: "[freeTalkChatTitle]",
      suffix: "",
    });
  });
  it("a tradução com o marcador no meio deixa sufixo", () => {
    const middle = (key: string) =>
      key === "practiceChatTitle" ? "A praticar {name} hoje" : `[${key}]`;
    expect(practiceTitleParts({ ...titleBase, locationLessonName: "act", t: middle })).toEqual({
      prefix: "A praticar ",
      practised: "act",
      suffix: " hoje",
    });
  });
  it("fora do modo prática não há nada a destacar", () => {
    expect(practiceTitleParts({ ...titleBase, isPracticeMode: false })).toBeNull();
  });
  it("nas avaliações não há nada a destacar", () => {
    expect(practiceTitleParts({ ...titleBase, headerMode: "exam" })).toBeNull();
    expect(practiceTitleParts({ ...titleBase, headerMode: "progress_check" })).toBeNull();
    expect(practiceTitleParts({ ...titleBase, headerMode: "assessment" })).toBeNull();
  });
  it("uma tradução sem o marcador não parte o título", () => {
    const broken = (key: string) => (key === "practiceChatTitle" ? "Practice" : `[${key}]`);
    expect(practiceTitleParts({ ...titleBase, locationLessonName: "act", t: broken })).toBeNull();
  });
});
