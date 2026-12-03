/**
 * src/lib/historyBuffer.ts
 *
 * Acrescenta entradas repetidas da página actual ao histórico do browser,
 * para o botão back não sair da página. Usado pelo GlobalBackBlocker
 * (App.tsx) a cada mudança de rota, e onde a navegação é feita com
 * `window.history.pushState` directamente (sem mudar a rota do React
 * Router).
 */
import { useEffect } from "react";

/** Quantas entradas se acrescentam de cada vez ao histórico. */
const HISTORY_BUFFER = 10;

/**
 * Empurra `bufferSize` cópias da entrada actual para o histórico. Cada back
 * gasta uma delas e deixa o aluno na mesma página, em vez de o tirar dali.
 */
export function fillHistoryBuffer(bufferSize: number = HISTORY_BUFFER): void {
  const currentState = window.history.state;
  for (let i = 0; i < bufferSize; i++) {
    window.history.pushState(currentState, "", window.location.href);
  }
}

/**
 * Mantém o botão back preso à página actual enquanto `active` for verdadeiro.
 *
 * O GlobalBackBlocker (App.tsx) enche o colchão do histórico a cada mudança de
 * rota, mas um ecrã que aparece **sem** mudar de rota (um modal, o passo de
 * activação do 2FA, o aviso de configuração noutro separador) não o reenche, e
 * o colchão pode já ter sido gasto. Aqui é reenchido à entrada e a cada back.
 *
 * @param active Ecrã aberto.
 */
export function useBackBlocked(active: boolean): void {
  useEffect(() => {
    if (!active) return;
    fillHistoryBuffer();
    const handlePop = () => fillHistoryBuffer();
    window.addEventListener("popstate", handlePop);
    return () => window.removeEventListener("popstate", handlePop);
  }, [active]);
}
