/**
 * src/components/chat/lesson/lessonStepMeta.ts
 *
 * Nome (chave de tradução), ícone e cor de cada step de uma lição. É daqui
 * que saem os ícones dos steps, tanto no chat como nos cartões do roadmap. A
 * cor é a do texto do step sobre o vidro escuro do cabeçalho do chat; o
 * roadmap tem as suas, em `STEP_CONFIG`.
 *
 * Os ícones são os mesmos que o hub do Practice usa para os seis skills
 * (pages/dashboard/practice/Practice.tsx): é uma lista só, para o mesmo skill
 * não ter uma cara nas lições e outra no Practice. Cada um nomeia o objecto da
 * acção e não a ferramenta de quem a programa.
 *
 * Traz também a escolha do título do modal de conclusão de um step, que
 * depende da contagem de acertos e não de nenhum componente.
 */
import {
  BookA,
  BookOpen,
  Compass,
  Headphones,
  Mic,
  PenLine,
  SpellCheck,
  Zap,
  type LucideIcon,
} from "lucide-react";
import { STEP_CONFIG } from "../../dashboard/roadmap/roadmapUtils";
import type { SummaryReport } from "../../../lib/lessonScript";

/** Como um step se apresenta no cabeçalho e na barra de steps. */
interface LessonStepMeta {
  /** Chave de tradução do nome do step. */
  labelKey: string;
  /** Ícone do step. */
  Icon: LucideIcon;
  /** Classe da cor do texto do step sobre o vidro escuro do cabeçalho. */
  color: string;
}

/**
 * Identificador do step → como se apresenta. Cobre os sete steps da lição,
 * pela ordem em que decorrem, mais o Progress Check que fecha a unidade. A
 * chave de tradução dos sete vem de `STEP_CONFIG`; o Progress Check, que não
 * é um step do roadmap, traz a sua.
 */
const LESSON_STEP_META: Record<string, LessonStepMeta> = {
  lesson_intro: { labelKey: STEP_CONFIG.lesson_intro.labelKey, Icon: Compass, color: "text-sky-300" },
  vocabulary: { labelKey: STEP_CONFIG.vocabulary.labelKey, Icon: BookA, color: "text-amber-300" },
  grammar_in_context: { labelKey: STEP_CONFIG.grammar_in_context.labelKey, Icon: SpellCheck, color: "text-violet-300" },
  reading: { labelKey: STEP_CONFIG.reading.labelKey, Icon: BookOpen, color: "text-emerald-300" },
  listening: { labelKey: STEP_CONFIG.listening.labelKey, Icon: Headphones, color: "text-blue-300" },
  speaking: { labelKey: STEP_CONFIG.speaking.labelKey, Icon: Mic, color: "text-pink-300" },
  writing: { labelKey: STEP_CONFIG.writing.labelKey, Icon: PenLine, color: "text-orange-300" },
  progress_check: { labelKey: "progressCheck", Icon: Zap, color: "text-indigo-300" },
};

/** Meta de um step; um step desconhecido usa a de vocabulary. */
export function lessonStepMeta(stepId: string): LessonStepMeta {
  return LESSON_STEP_META[stepId] ?? LESSON_STEP_META.vocabulary;
}

/** Fracção de acertos à primeira a partir da qual o título é o elogio cheio. */
const TITLE_HIGH = 0.8;
/** Fracção abaixo da qual o título passa ao terceiro patamar. */
const TITLE_MID = 0.5;

/**
 * Chave de tradução do título do modal de conclusão, escolhida pela fracção de
 * acertos à primeira: `stepCompleteTitle` em >= 0.8, `stepCompleteTitleMid` em
 * [0.5, 0.8[, `stepCompleteTitleLow` abaixo de 0.5.
 *
 * Os três são de encorajamento e nenhum nomeia o erro: o título do modal não
 * é o sítio onde se diz ao aluno o que correu mal.
 *
 * Sem `first_try` (um step sem exercícios corrigidos) ou com `total` a zero,
 * devolve `stepCompleteTitle`: não há contagem por onde escolher.
 */
export function stepTitleKey(firstTry: SummaryReport["first_try"]): string {
  if (!firstTry || firstTry.total <= 0) return "stepCompleteTitle";
  const ratio = firstTry.correct / firstTry.total;
  if (ratio >= TITLE_HIGH) return "stepCompleteTitle";
  if (ratio >= TITLE_MID) return "stepCompleteTitleMid";
  return "stepCompleteTitleLow";
}
