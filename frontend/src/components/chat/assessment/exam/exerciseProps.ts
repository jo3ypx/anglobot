/**
 * src/components/chat/assessment/exam/exerciseProps.ts
 *
 * As props que os componentes de exercício do exame recebem. São sempre as
 * mesmas, porque quem as passa é sempre o mesmo sítio
 * (pickExamExerciseComponent.tsx): o exercício, as respostas do módulo e a
 * função que guarda uma resposta, mais o que o módulo acrescenta — as
 * reproduções de áudio no Listening e a sessão no Speaking.
 *
 * Um exercício com uma prop só sua (um tempo de resposta próprio, por exemplo)
 * escreve-a com uma intersecção: `ExamSpeakingViewProps & { … }`.
 */
import type { ExamExercise } from "../../../../hooks/chat/exam/examTypes";
import type { AssessmentAnswerProps, AssessmentAudioProps } from "../shared/exerciseProps";

/**
 * O que todos os exercícios do exame recebem. É o que basta ao Reading/Use of
 * English e ao Writing.
 */
export interface ExamExerciseViewProps extends AssessmentAnswerProps {
  /** Exercício do exame; `content` traz o formato próprio deste tipo. */
  exercise: ExamExercise;
}

/** O que os exercícios de Listening recebem: o acima mais o áudio. */
export interface ExamListeningViewProps
  extends ExamExerciseViewProps,
    AssessmentAudioProps {}

/** O que os exercícios de Speaking recebem: o comum mais a sessão. */
export interface ExamSpeakingViewProps extends ExamExerciseViewProps {
  /** Sessão de exame em curso; a transcrição e os diálogos precisam dela. */
  sessionId: number | null;
}

/**
 * Tudo o que um exercício do exame pode precisar, junto. É o que
 * `pickExamExerciseComponent` recebe, porque escolhe entre tipos que precisam
 * de coisas diferentes e tem de as ter todas à mão.
 */
export interface ExamExerciseInputProps
  extends ExamListeningViewProps,
    ExamSpeakingViewProps {
  /** Nível do exame; alguns tipos ajustam os tempos por nível. */
  level: string;
}
