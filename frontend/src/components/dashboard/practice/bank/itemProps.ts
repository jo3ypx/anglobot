/**
 * src/components/dashboard/practice/bank/itemProps.ts
 *
 * As props dos componentes que desenham as perguntas de um exercício do banco
 * do Practice. São sempre as mesmas, porque quem as passa é sempre o
 * `PracticeExerciseBlock`: o conteúdo do exercício, as respostas, a função que
 * guarda uma resposta e a correcção quando já existe.
 */
import type { BankContent, GradeResult } from "../../../../lib/practiceBank";

/** O que os componentes de perguntas de um exercício do banco recebem. */
export interface BankItemsProps {
  /** Conteúdo do exercício: as perguntas e o material que as acompanha. */
  content: BankContent;
  /** Resposta dada em cada pergunta, por número de pergunta. */
  answers: Record<string, string>;
  /** Guarda a resposta dada na pergunta indicada. */
  onAnswer: (number: number, value: string) => void;
  /** Correcção do exercício; null antes de ser corrigido. */
  grade: GradeResult | null;
}
