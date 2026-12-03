/**
 * src/components/chat/assessment/shared/exerciseProps.ts
 *
 * As partes das props de um exercício que o exame e o Progress Check têm
 * iguais. Cada um junta-as ao seu tipo de exercício em `exerciseProps.ts`
 * (exam/ e progress_check/), que é o que os componentes importam.
 */

/**
 * A posição do exercício no módulo. Fica à parte porque é a única prop que o
 * cabeçalho do exercício usa e os componentes do tipo não recebem: o exame e
 * o Progress Check juntam-na cada um ao seu tipo de entrada.
 */
export interface AssessmentExerciseIndexProps {
  /** Posição do exercício no módulo, mostrada no número ao lado do enunciado. */
  exerciseIndex: number;
}

/** O que qualquer exercício precisa para ler e guardar respostas. */
export interface AssessmentAnswerProps {
  /** Respostas dadas até agora, por chave "{exercise_number}-{pergunta}". */
  answers: Record<string, string>;
  /**
   * Guarda a resposta dada na chave indicada: a letra escolhida nos tipos de
   * escolha, o texto escrito nos de resposta livre.
   */
  onSelect: (questionKey: string, answer: string) => void;
}

/**
 * O que os exercícios de Listening precisam além disso. A contagem vem de
 * fora (hooks/chat/assessment/useAudioPlays.ts) para não voltar a zero quando
 * se sai do exercício e se volta.
 */
export interface AssessmentAudioProps {
  /** Reproduções já gastas de cada ficheiro de áudio. */
  audioPlaysUsed: Record<string, number>;
  /** Conta mais uma reprodução do ficheiro indicado. */
  onAudioPlay: (src: string) => void;
}
