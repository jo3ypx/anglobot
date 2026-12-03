/**
 * src/lib/pageTitle.ts
 *
 * O título do separador de cada página, sem o nome da app (usado por
 * components/common/DocumentTitle.tsx).
 */
import { STEP_CONFIG } from "../components/dashboard/roadmap/roadmapUtils";

/** Nome da app, acrescentado ao título pelo DocumentTitle. */
export const APP_NAME = "AngloBot";

/** Página do Practice → chave do título (as mesmas dos cartões). */
const PRACTICE_PAGES: Record<string, string> = {
  suggestions: "suggestedForYou",
  "free-talk": "pageTitleFreeTalk",
  "word-of-the-day": "wordOfTheDay",
  saved: "savedCardTitle",
  grammar: "myGrammar",
  vocabulary: "myVocabulary",
  writing: "myWriting",
  speaking: "mySpeaking",
  listening: "myListening",
  reading: "myReading",
};

/** O título da página em `pathname`, sem o nome da app; "" sem título próprio. */
export function pageTitleFor(pathname: string, t: (key: string) => string): string {
  const parts = pathname.split("/").filter(Boolean);
  const [first, second, third] = parts;
  if (!first || first === "login") return t("pageTitleLogin");
  if (first === "register") return t("pageTitleRegister");
  if (first === "pass-recovery" || first === "password-reset") return t("pageTitlePasswordRecovery");
  if (first === "email-verify") return t("pageTitleEmailVerify");
  if (first === "onboarding") return second === "placement" ? t("pageTitlePlacement") : t("pageTitleOnboarding");
  if (first === "dashboard") {
    if (second === "practice") return third ? t(PRACTICE_PAGES[third] ?? "practice") : t("practice");
    if (second === "profile") return t("profile");
    return t("lessons");
  }
  if (first === "lesson") return third && STEP_CONFIG[third] ? t(STEP_CONFIG[third].labelKey) : t("lessons");
  if (first === "progress-check") return t("pageTitleProgressCheck");
  if (first === "level-exam") return t("pageTitleLevelExam").replace("{level}", second ?? "");
  if (first === "practice") {
    if (second === "free-talk") return t("pageTitleFreeTalk");
    return second && PRACTICE_PAGES[second] ? `${t(PRACTICE_PAGES[second])} — ${t("pageTitlePracticeExercises")}` : t("practice");
  }
  return "";
}
