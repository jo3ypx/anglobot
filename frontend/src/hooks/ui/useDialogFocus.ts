/**
 * src/hooks/ui/useDialogFocus.ts
 *
 * A gestão do foco de um diálogo desenhado à mão:
 * enquanto `active`, leva o foco para dentro do contentor, prende-o lá (Tab e
 * Shift+Tab dão a volta, com os focáveis lidos a cada tecla, porque o conteúdo
 * muda) e fecha com Esc (`onClose`). Ao terminar devolve o foco a quem o tinha
 * antes, ou ao `returnFocus` quando esse elemento já não está ligado ao
 * documento — é o caso do botão de menu, que se esconde com a barra lateral
 * aberta.
 *
 * O `Modal` comum tem a sua própria gestão; isto é para o que não usa o
 * `Modal`: a barra lateral em ecrã pequeno, o fim do step, o microfone e o
 * *Antes de começar*.
 */
import { useEffect, useRef } from "react";

/** O selector dos elementos que podem receber foco por Tab. */
const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

/** Os elementos focáveis e visíveis dentro de `container`, pela ordem do documento. */
export function focusableIn(container: HTMLElement): HTMLElement[] {
  return [...container.querySelectorAll<HTMLElement>(FOCUSABLE)].filter(
    (el) => !el.closest("[inert]") && el.getAttribute("aria-hidden") !== "true",
  );
}

/**
 * Prende o foco dentro do diálogo enquanto ele está aberto e devolve-o ao
 * fechar.
 *
 * @param containerRef O elemento do diálogo.
 * @param active Com false, o hook não mexe no foco.
 * @param onClose Chamado ao carregar em Esc.
 * @param returnFocus Elemento que fica com o foco quando quem o tinha antes já
 *   não existe.
 */
export function useDialogFocus(
  containerRef: React.RefObject<HTMLElement | null>,
  active: boolean,
  onClose?: () => void,
  returnFocus?: () => HTMLElement | null,
): void {
  // As funções mais recentes, sem reiniciar o efeito a cada render.
  const onCloseRef = useRef(onClose);
  const returnFocusRef = useRef(returnFocus);
  useEffect(() => {
    onCloseRef.current = onClose;
    returnFocusRef.current = returnFocus;
  }, [onClose, returnFocus]);

  useEffect(() => {
    const container = containerRef.current;
    if (!active || !container) return;
    const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const first = focusableIn(container)[0];
    (first ?? container).focus();

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && onCloseRef.current) {
        event.stopPropagation();
        onCloseRef.current();
        return;
      }
      if (event.key !== "Tab") return;
      const items = focusableIn(container);
      if (items.length === 0) {
        event.preventDefault();
        container.focus();
        return;
      }
      const firstItem = items[0];
      const lastItem = items[items.length - 1];
      const current = document.activeElement;
      if (event.shiftKey && (current === firstItem || !container.contains(current))) {
        event.preventDefault();
        lastItem.focus();
      } else if (!event.shiftKey && (current === lastItem || !container.contains(current))) {
        event.preventDefault();
        firstItem.focus();
      }
    };
    document.addEventListener("keydown", onKeyDown, true);
    return () => {
      document.removeEventListener("keydown", onKeyDown, true);
      const target = previous && previous.isConnected ? previous : (returnFocusRef.current?.() ?? null);
      // Depois do render que fecha o diálogo (o botão de volta pode reaparecer).
      window.setTimeout(() => {
        const fallback = target && target.isConnected ? target : returnFocusRef.current?.();
        fallback?.focus();
      }, 0);
    };
  }, [active, containerRef]);
}
