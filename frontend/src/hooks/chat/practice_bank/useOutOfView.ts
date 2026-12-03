/**
 * src/hooks/chat/practice_bank/useOutOfView.ts
 *
 * Diz se um elemento saiu por completo da área de scroll do chat, e para que
 * lado: é o que decide o chip "Voltar ao exercício" da aula de exercícios do
 * Practice. Um cartão só parcialmente à vista conta como à vista.
 *
 * Usa IntersectionObserver com a área de scroll como raiz. Sem ele (jsdom, ou
 * um browser muito antigo), devolve sempre null e o chip nunca aparece — o
 * exercício continua ao alcance pelo scroll normal.
 */
import { useEffect, useState, type RefObject } from "react";

/** Para que lado da área de scroll o elemento saiu. */
export type OutOfViewSide = "above" | "below";

/**
 * Devolve o lado para onde o elemento saiu, ou null enquanto ele estiver
 * visível, nem que seja em parte.
 *
 * @param rootRef A área de scroll contra a qual se mede.
 * @param target O elemento a vigiar; null desliga a vigilância.
 */
export function useOutOfView(
  rootRef: RefObject<HTMLElement | null>,
  target: HTMLElement | null,
): OutOfViewSide | null {
  const [side, setSide] = useState<{ target: HTMLElement; side: OutOfViewSide } | null>(null);

  useEffect(() => {
    if (!target || typeof IntersectionObserver === "undefined") return;
    const observer = new IntersectionObserver(
      (entries) => {
        const entry = entries[entries.length - 1];
        if (!entry) return;
        if (entry.isIntersecting) {
          setSide(null);
          return;
        }
        const rootTop = entry.rootBounds?.top ?? 0;
        setSide({ target, side: entry.boundingClientRect.top < rootTop ? "above" : "below" });
      },
      { root: rootRef.current, threshold: 0 },
    );
    observer.observe(target);
    return () => observer.disconnect();
  }, [rootRef, target]);

  // O resultado guardado só vale para o elemento que o produziu: ao mudar de
  // exercício, o chip não aparece com a posição do anterior.
  return side && side.target === target ? side.side : null;
}
