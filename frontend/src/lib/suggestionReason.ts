/**
 * src/lib/suggestionReason.ts
 *
 * O texto do motivo de cada sugestão do *Suggested for you*
 * (pages/dashboard/practice/Suggestions.tsx). O servidor decide o motivo e
 * manda o código e os números (selectors/practice/suggestions.py); aqui só se
 * escreve na língua da interface.
 */
import type { BankSkill } from "./practiceBank";

/** Uma sugestão, tal como o servidor a envia. */
export interface Suggestion {
  /** `review` revê algo já feito; `new` propõe matéria ainda não tocada. */
  kind: "review" | "new";
  /** A competência do exercício sugerido. */
  skill: BankSkill;
  /** Identificador do exercício no banco, usado para o abrir. */
  exercise_id: number;
  /** Código da unidade a que o exercício pertence (ex.: "B1_U1"). */
  unit_code: string;
  /** Título da unidade; ausente quando o servidor não o envia. */
  unit_title?: string;
  /** Tema do exercício, mostrado no cartão. */
  topic: string;
  /**
   * O motivo decidido pelo servidor: o código escolhe a frase, e os restantes
   * campos são os números e nomes que entram nela.
   */
  reason: { code: string; score?: number; max_score?: number; topic?: string; step?: string };
}

/** Skill → chave do nome do skill. */
export const SKILL_KEYS: Record<BankSkill, string> = {
  vocabulary: "skillVocabulary",
  grammar: "skillGrammar",
  reading: "skillReading",
  listening: "skillListening",
  writing: "skillWriting",
  speaking: "skillSpeaking",
};

/**
 * A frase do motivo na língua da interface. O `reason.code` escolhe a chave de
 * tradução e os restantes campos entram nos lugares marcados; os números em
 * falta contam como zero.
 */
export function suggestionReasonText(suggestion: Suggestion, t: (key: string) => string): string {
  const skill = t(SKILL_KEYS[suggestion.skill]);
  const { reason } = suggestion;
  const score = String(reason.score ?? 0);
  const max = String(reason.max_score ?? 0);
  switch (reason.code) {
    case "low_score":
      return t("suggestionReasonLowScore")
        .replace("{score}", score)
        .replace("{max}", max)
        .replace("{topic}", reason.topic ?? suggestion.topic);
    case "lesson_miss":
      return t("suggestionReasonLessonMiss").replace("{skill}", skill).replace("{score}", score).replace("{max}", max);
    case "saved_material":
      return t("suggestionReasonSavedMaterial")
        .replace("{skill}", skill)
        .replace("{unit}", suggestion.unit_title || suggestion.unit_code);
    case "weak_skill":
      return t("suggestionReasonWeakSkill").replace("{score}", score).replace("{max}", max).replace("{skill}", skill);
    case "not_started_skill":
      return t("suggestionReasonNotStarted").replace("{skill}", skill);
    default:
      return t("suggestionReasonLessPractised").replace("{skill}", skill);
  }
}
