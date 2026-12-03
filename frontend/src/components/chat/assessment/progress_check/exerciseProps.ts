/**
 * src/components/chat/assessment/progress_check/exerciseProps.ts
 *
 * As props que os componentes de exercício do Progress Check recebem, pelo
 * mesmo motivo que as do exame (exam/exerciseProps.ts): quem as passa é sempre
 * pickProgressCheckExerciseComponent.tsx.
 *
 * Os exercícios de Speaking são a excepção: recebem o `content` já tratado, e
 * não o exercício inteiro, porque cada um tem o seu formato de conteúdo.
 */
import type { ProgressCheckExercise } from "./ProgressCheckExercise";
import type { AssessmentAnswerProps, AssessmentAudioProps } from "../shared/exerciseProps";

/**
 * O que os exercícios de Reading/Use of English e de Writing do Progress Check
 * recebem.
 */
export interface ProgressCheckExerciseViewProps extends AssessmentAnswerProps {
  /** Exercício do Progress Check; `content` traz o formato deste tipo. */
  exercise: ProgressCheckExercise;
}

/** O que os exercícios de Listening recebem: o acima mais o áudio. */
export interface ProgressCheckListeningViewProps
  extends ProgressCheckExerciseViewProps,
    AssessmentAudioProps {}

/**
 * Tudo o que um exercício do Progress Check pode precisar, junto. É o que
 * `pickProgressCheckExerciseComponent` recebe, porque escolhe entre tipos que
 * precisam de coisas diferentes e tem de as ter todas à mão.
 */
export interface ProgressCheckExerciseInputProps
  extends ProgressCheckListeningViewProps {
  /** Sessão de Progress Check em curso, usada na transcrição do Speaking. */
  sessionId: number | null;
  /** Avisa que um exercício de Speaking chegou ao fim. */
  onComplete: () => void;
}

/**
 * O que os exercícios de Speaking recebem.
 *
 * @typeParam TContent Formato do conteúdo deste tipo de exercício.
 */
export interface ProgressCheckSpokenViewProps<TContent> {
  /** Número do exercício no módulo; prefixa as chaves das respostas. */
  exerciseNumber: number;
  /** Conteúdo do exercício, no formato do seu tipo. */
  content: TContent;
  /** Sessão de Progress Check em curso, usada na transcrição. */
  sessionId: number | null;
  /** Respostas do módulo, partilhadas entre exercícios. */
  answers: Record<string, string>;
  /** Guarda a transcrição na chave indicada. */
  onSelect: (questionKey: string, value: string) => void;
  /** Avisa que o exercício chegou ao fim. */
  onComplete: () => void;
}
