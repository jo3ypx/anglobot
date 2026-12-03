/**
 * src/hooks/chat/assessment/useModuleTimer.ts
 *
 * Temporizador decrescente de um módulo de avaliação, em segundos.
 * Conta de 1 em 1 segundo depois de `startTimer`, pára sozinho em 0 e é
 * parado quando o componente desmonta.
 */
import { useState, useCallback, useEffect, useRef } from "react";

/** Estado e controlos devolvidos por `useModuleTimer`. */
export interface ModuleTimer {
  /** Segundos que faltam no módulo actual. */
  timerSeconds: number;
  /** Duração total do módulo actual, em segundos. */
  timerTotal: number;
  /** Percentagem já decorrida (0–100), arredondada às unidades. */
  timerProgress: number;
  /** Inicia a contagem. Não faz nada se já estiver a contar. */
  startTimer: () => void;
  /** Pára a contagem sem alterar os segundos restantes. */
  stopTimer: () => void;
  /**
   * Define a duração de um módulo novo. Não inicia nem pára a contagem.
   *
   * @param totalSeconds Duração total do módulo.
   * @param remainingSeconds Segundos restantes; igual à duração total
   *   quando omitido.
   */
  resetTimer: (totalSeconds: number, remainingSeconds?: number) => void;
}

/**
 * Cria o temporizador de um módulo.
 *
 * @param initialTotalSeconds Duração inicial, usada até à primeira
 *   chamada a `resetTimer`.
 */
export function useModuleTimer(initialTotalSeconds: number): ModuleTimer {
  const [timerTotal, setTimerTotal] = useState(initialTotalSeconds);
  const [timerSeconds, setTimerSeconds] = useState(timerTotal);
  /** Identificador do `setInterval` activo, ou null quando parado. */
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const timerProgress = Math.round(
    ((timerTotal - timerSeconds) / timerTotal) * 100,
  );

  const startTimer = useCallback(() => {
    if (timerRef.current) return;
    timerRef.current = setInterval(() => {
      setTimerSeconds((s) => {
        if (s <= 1) {
          clearInterval(timerRef.current!);
          timerRef.current = null;
          return 0;
        }
        return s - 1;
      });
    }, 1000);
  }, []);

  const stopTimer = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  const resetTimer = useCallback(
    (totalSeconds: number, remainingSeconds: number = totalSeconds) => {
      setTimerTotal(totalSeconds);
      setTimerSeconds(remainingSeconds);
    },
    [],
  );

  useEffect(() => {
    return () => stopTimer();
  }, [stopTimer]);

  return { timerSeconds, timerTotal, timerProgress, startTimer, stopTimer, resetTimer };
}
