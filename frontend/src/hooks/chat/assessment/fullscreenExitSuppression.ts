/**
 * src/hooks/chat/assessment/fullscreenExitSuppression.ts
 *
 * Período de tolerância para saídas de fullscreen durante uma avaliação.
 * Pedir uma permissão do browser (por exemplo, o microfone) tira a página
 * do fullscreen para mostrar o pedido; quem vai pedir a permissão chama
 * `suppressNextFullscreenExit` antes, e o `useAssessmentGuard` não conta
 * essa saída como abandono enquanto o período não terminar.
 */
import { useEffect, useRef } from "react";

/** Evento global que abre o período de tolerância. */
const SUPPRESS_FULLSCREEN_EXIT_EVENT = "anglobot:suppress-fullscreen-exit";

/** Duração, em ms, do período de tolerância quando não é indicada. */
const DEFAULT_SUPPRESSION_MS = 4000;

/**
 * Abre um período de tolerância de `ms` milissegundos. Chamar imediatamente
 * antes de pedir uma permissão do browser.
 */
export function suppressNextFullscreenExit(ms: number = DEFAULT_SUPPRESSION_MS): void {
  window.dispatchEvent(
    new CustomEvent<{ ms: number }>(SUPPRESS_FULLSCREEN_EXIT_EVENT, {
      detail: { ms },
    }),
  );
}

/**
 * Enquanto `active`, escuta `suppressNextFullscreenExit` e devolve um ref
 * com o instante (`Date.now()`) em que o período de tolerância termina.
 */
export function useFullscreenExitSuppression(
  active: boolean,
): React.RefObject<number> {
  const suppressUntilRef = useRef(0);

  useEffect(() => {
    if (!active) return;
    const handleSuppressEvent = (e: Event) => {
      const ms = (e as CustomEvent<{ ms: number }>).detail?.ms ?? DEFAULT_SUPPRESSION_MS;
      suppressUntilRef.current = Date.now() + ms;
    };
    window.addEventListener(SUPPRESS_FULLSCREEN_EXIT_EVENT, handleSuppressEvent);
    return () =>
      window.removeEventListener(SUPPRESS_FULLSCREEN_EXIT_EVENT, handleSuppressEvent);
  }, [active]);

  return suppressUntilRef;
}
