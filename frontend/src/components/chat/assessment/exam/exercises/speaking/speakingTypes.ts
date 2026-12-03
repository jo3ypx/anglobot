/**
 * src/components/chat/assessment/exam/exercises/speaking/speakingTypes.ts
 *
 * Tipos e limites do diálogo do Speaking Exercise 3 do exame, partilhados por
 * IllustratedCollaborativeTask.tsx e CollaborativeTask.tsx.
 */

/** Uma fala do diálogo da Exercise 3. */
export interface DialogueTurn {
  /** Quem fala: `user` é o candidato, `bot` é o interlocutor gerado. */
  role: "user" | "bot";
  /** O texto da fala, já transcrito no caso do candidato. */
  text: string;
}

/**
 * Número máximo de falas do candidato por cartão do diálogo. Ao chegar a este
 * número o cartão fecha e passa-se ao seguinte, o que mantém a Exercise 3
 * perto do tempo real (cerca de um minuto por cartão) e impede um diálogo sem
 * fim.
 */
export const DIALOGUE_MAX_USER_TURNS = 2;
