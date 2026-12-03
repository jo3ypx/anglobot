/**
 * src/hooks/ui/useModalTransition.ts
 *
 * Estado de entrada e de saída dos modais (pop a abrir e a fechar), com o
 * fecho adiado até ao fim da animação. Usado pelo Modal.tsx partilhado e pelos
 * modais com layout próprio (BeforeYouBeginModal.tsx,
 * MicrophoneRequiredModal.tsx).
 *
 * Só para overlays (position: fixed, por cima da página); painéis embutidos no
 * layout da página não usam este hook.
 */
import { useEffect, useState } from "react";

/** O que o modal precisa de saber para se desenhar durante a transição. */
export interface ModalTransitionState {
  /** true enquanto o modal deve continuar montado (aberto OU a animar a saída) */
  shouldRender: boolean;
  /** true só durante a janela da animação de saída — usar para trocar as classes animate-in por animate-out */
  isClosing: boolean;
}

/**
 * Abrir levanta logo `shouldRender`. Fechar levanta `isClosing` e só baixa
 * `shouldRender` passados `durationMs`, para a animação de saída ter tempo de
 * correr. Reabrir a meio da saída cancela a contagem.
 *
 * @param isOpen O modal deve estar aberto.
 * @param durationMs Duração da animação de saída, em milissegundos.
 */
export function useModalTransition(
  isOpen: boolean,
  durationMs = 200,
): ModalTransitionState {
  const [shouldRender, setShouldRender] = useState(isOpen);
  const [isClosing, setIsClosing] = useState(false);

  useEffect(() => {
    if (isOpen) {
      // Sincroniza o estado interno de animação com a prop isOpen: depende de
      // um temporizador, por isso não pode ser calculado durante o render.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setShouldRender(true);
      setIsClosing(false);
      return;
    }
    if (!shouldRender) return;
    setIsClosing(true);
    const timer = setTimeout(() => {
      setShouldRender(false);
      setIsClosing(false);
    }, durationMs);
    return () => clearTimeout(timer);
    // shouldRender fica deliberadamente fora das deps: só uma mudança de
    // isOpen deve disparar a transição. Com ele nas deps, pô-lo a false no fim
    // da animação voltava a correr o efeito e reabria a contagem.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen, durationMs]);

  return { shouldRender, isClosing };
}
