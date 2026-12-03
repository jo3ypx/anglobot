/**
 * src/hooks/chat/assessment/useAudioPlays.ts
 *
 * Contagem de reproduções de cada ficheiro de áudio durante um módulo de
 * avaliação. O estado vive no fluxo, e não no componente do exercício,
 * para que sair de um exercício e voltar não reponha a contagem e não
 * permita ultrapassar o `plays_allowed` do exercício.
 */
import { useState, useCallback } from "react";
import { resetExamAudioState } from "../../../components/chat/assessment/shared/ui/examAudioSingleton";

/** Estado e controlos devolvidos por `useAudioPlays`. */
export interface AudioPlays {
  /** Número de reproduções já feitas, por URL do ficheiro de áudio. */
  audioPlaysUsed: Record<string, number>;
  /**
   * Regista uma reprodução.
   *
   * @param src URL do ficheiro de áudio reproduzido.
   */
  recordAudioPlay: (src: string) => void;
  /**
   * Apaga todas as contagens e o registo global do áudio em reprodução
   * (`examAudioSingleton`). Chamado quando começa um módulo novo, para que
   * um estado de "áudio a tocar" do módulo anterior não bloqueie a
   * navegação entre exercícios.
   */
  resetAudioPlays: () => void;
}

/** Cria a contagem de reproduções de áudio de um fluxo de avaliação. */
export function useAudioPlays(): AudioPlays {
  const [audioPlaysUsed, setAudioPlaysUsed] = useState<Record<string, number>>(
    {},
  );
  const recordAudioPlay = useCallback((src: string) => {
    setAudioPlaysUsed((prev) => ({ ...prev, [src]: (prev[src] ?? 0) + 1 }));
  }, []);

  const resetAudioPlays = useCallback(() => {
    setAudioPlaysUsed({});
    resetExamAudioState();
  }, []);

  return { audioPlaysUsed, recordAudioPlay, resetAudioPlays };
}
