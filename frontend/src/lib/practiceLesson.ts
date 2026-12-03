/**
 * src/lib/practiceLesson.ts
 *
 * Tipos e funções puras da aula de exercícios do Practice, sem
 * React: a conversa à volta de cada exercício do banco, o histórico que vai
 * para POST /api/practice/bank/lesson-turn/, a fala de recurso quando o pedido
 * falha, e a página e o título de cada cartão.
 *
 * O estado da aula vive em hooks/chat/practice_bank/usePracticeBankLesson.ts;
 * a correcção continua a ser só do código (POST /api/practice/bank/answer/).
 */
import type { LLMHistoryEntry, MessageType } from "../types";
import type { BankExercise, BankSkill } from "./practiceBank";

/** Fases da fala do bot (espelha lesson_turn.STAGES no backend). */
export type LessonStage = "open" | "message" | "after_check";

/** Números da correcção que o servidor contou e já mostrou ao aluno. */
export interface LessonScore {
  /** Respostas certas contadas pelo servidor. */
  correct: number;
  /** Total de respostas do exercício. */
  total: number;
}

/** Um exercício da aula: a abertura do bot, o exercício e a conversa sobre ele. */
export interface PracticeLessonItem {
  /** Chave estável do item na lista, para o React o reconhecer entre renderizações. */
  key: string;
  /** O exercício do banco que este item mostra. */
  exercise: BankExercise;
  /** Fala do bot antes do exercício. */
  opening: string;
  /** Conversa depois do exercício: perguntas do aluno, respostas e o fecho. */
  messages: MessageType[];
  /** Pedidos ao bot em curso para este exercício. */
  pending: number;
  /** true depois de pedido o fecho (after_check); só há um por exercício. */
  closed: boolean;
}

/**
 * Limite de caracteres de cada texto enviado (message e cada entrada do
 * histórico), o mesmo do serializer: acima disso o servidor recusa o pedido.
 */
export const LESSON_TEXT_MAX = 2000;

/**
 * Entradas do histórico enviadas: as últimas 4 trocas (aluno + bot). O
 * servidor só usa essas (HISTORY_TURNS) e aceita no máximo 40.
 */
export const LESSON_HISTORY_ENTRIES = 8;

/** Página do cartão de cada skill (destino de "Voltar" e do X). */
export const PRACTICE_CARD_PATHS: Record<BankSkill, string> = {
  vocabulary: "/dashboard/practice/vocabulary",
  grammar: "/dashboard/practice/grammar",
  reading: "/dashboard/practice/reading",
  listening: "/dashboard/practice/listening",
  writing: "/dashboard/practice/writing",
  speaking: "/dashboard/practice/speaking",
};

/** Chave de tradução do título do cartão de cada skill. */
export const PRACTICE_CARD_TITLES: Record<BankSkill, string> = {
  vocabulary: "myVocabulary",
  grammar: "myGrammar",
  reading: "myReading",
  listening: "myListening",
  writing: "myWriting",
  speaking: "mySpeaking",
};

/** Nome de cada skill na fala do bot, que é sempre em inglês. */
const SKILL_IN_WORDS: Record<BankSkill, string> = {
  vocabulary: "vocabulary",
  grammar: "grammar",
  reading: "reading",
  listening: "listening",
  writing: "writing",
  speaking: "speaking",
};

/**
 * As duas falas com que a aula de exercícios abre, antes de haver exercício
 * nenhum: o bot cumprimenta e diz o que vem a seguir, e o aluno decide quando
 * começa ("I'm ready").
 *
 * A aula tem **um** exercício e acaba nele, por isso a abertura não promete
 * uma sequência: anunciar um exercício de cada vez põe o aluno à espera de
 * outro que não vem.
 *
 * As duas falas saem do ecrã no "I'm ready": são a apresentação, não a aula.
 */
export function practiceIntroMessages(skill: BankSkill, variant: "UK" | "US"): string[] {
  const verb = variant === "US" ? "practice" : "practise";
  return [
    `Hello! Welcome to your ${SKILL_IN_WORDS[skill]} practice.`,
    `We'll ${verb} one exercise together. I'll explain what to do, and you can ask me ` +
      "anything about it while you work. Shall we begin?",
  ];
}

/**
 * Abertura do exercício quando o pedido ao servidor falha (rede, erro HTTP).
 * Texto do código, sem conteúdo do exercício além do tema, que o aluno já vê
 * no cabeçalho do bloco. O bot fala sempre inglês.
 */
export function fallbackOpening(exercise: BankExercise, variant: "UK" | "US"): string {
  const verb = variant === "US" ? "practice" : "practise";
  return `Let's ${verb} "${exercise.content.topic}".`;
}

/** Corta um texto ao limite do serializer. */
export function clipLessonText(text: string): string {
  return text.length > LESSON_TEXT_MAX ? text.slice(0, LESSON_TEXT_MAX) : text;
}

/**
 * Histórico da aula de um exercício, no formato do serializer: a abertura do
 * bot seguida da conversa, só as últimas LESSON_HISTORY_ENTRIES entradas, cada
 * uma cortada ao limite. Nunca inclui nada de outros exercícios: a conversa
 * está presa ao exercício em que foi feita.
 */
export function lessonHistory(item: Pick<PracticeLessonItem, "opening" | "messages">): LLMHistoryEntry[] {
  const entries: LLMHistoryEntry[] = [
    { role: "assistant", content: item.opening },
    ...item.messages.filter((message) => !message.offRecord && !message.notice).map((message): LLMHistoryEntry => ({
      role: message.sender === "user" ? "user" : "assistant",
      content: message.text,
    })),
  ];
  return entries
    .filter((entry) => entry.content.trim() !== "")
    .slice(-LESSON_HISTORY_ENTRIES)
    .map((entry) => ({ ...entry, content: clipLessonText(entry.content) }));
}

/**
 * Pontuação válida para o fecho, ou null: inteiros, total positivo e certas
 * entre 0 e o total (as mesmas regras do serializer, para o pedido não ser
 * recusado por um valor que a interface nunca devia ter mandado).
 */
export function validLessonScore(score: LessonScore | null | undefined): LessonScore | null {
  if (!score) return null;
  const { correct, total } = score;
  if (!Number.isInteger(correct) || !Number.isInteger(total)) return null;
  if (total <= 0 || correct < 0 || correct > total || total > 200) return null;
  return { correct, total };
}

/**
 * O exercício está à espera da resposta a uma pergunta do aluno (a última
 * mensagem é a pergunta, na conversa ao lado): o indicador de escrita fica lá.
 */
export function isPracticeAsking(item: Pick<PracticeLessonItem, "messages" | "pending">): boolean {
  const last = item.messages[item.messages.length - 1];
  return item.pending > 0 && !!last && last.aside === true && last.sender === "user";
}
