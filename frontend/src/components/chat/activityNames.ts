/**
 * src/components/chat/activityNames.ts
 *
 * A chave de tradução do nome de cada actividade, para os dois sítios que a
 * nomeiam num aviso: a porta de entrada (`ChatEntryGate`) e o aviso dos
 * cartões (`ActivityBusyModal`). Escrita uma vez, para as duas dizerem o
 * mesmo.
 */
import type { ActivityKind } from "../../lib/activityLock";

/** Nome legível de cada actividade, por chave de tradução. */
export const ACTIVITY_NAME_KEY: Record<ActivityKind, string> = {
  lesson: "activityLesson",
  progress_check: "activityProgressCheck",
  level_exam: "activityLevelExam",
  "free-talk": "activityFreeTalk",
  "practice-bank": "activityPracticeBank",
};
