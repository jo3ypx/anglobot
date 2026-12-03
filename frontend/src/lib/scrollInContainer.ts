/**
 * src/lib/scrollInContainer.ts
 *
 * Leva um elemento à vista mexendo só no contentor com scroll mais próximo
 * (por exemplo, a área de mensagens do chat).
 *
 * Porque não `scrollIntoView`: essa função faz scroll a TODOS os antepassados,
 * incluindo os que têm `overflow: hidden` (o browser deixa mexer-lhes por
 * código). No chat, isso fazia subir a página inteira: o cabeçalho ficava
 * cortado e aparecia um espaço vazio por baixo da caixa de texto.
 *
 * Uso:
 *   scrollElementIntoContainer(elemento, { block: "start", behavior: "smooth" });
 */

/** Como levar o elemento à vista. */
export interface ScrollInContainerOptions {
  /** "start": o elemento fica no topo; "end": o fim do elemento fica no fundo. */
  block?: "start" | "end";
  /** "auto" salta para a posição; "smooth" anima. */
  behavior?: ScrollBehavior;
  /** Espaço entre o elemento e a borda do contentor, em píxeis. */
  margin?: number;
}

/** Valores de `overflow-y` que fazem de um elemento um contentor com scroll. */
const SCROLLABLE = /(auto|scroll|overlay)/;

/** O antepassado mais próximo com scroll vertical próprio, ou null. */
export function scrollableAncestor(element: HTMLElement): HTMLElement | null {
  let node = element.parentElement;
  while (node) {
    const style = window.getComputedStyle(node);
    if (SCROLLABLE.test(style.overflowY)) return node;
    node = node.parentElement;
  }
  return null;
}

/**
 * Faz scroll ao contentor do elemento para o mostrar. Não mexe em mais nenhum
 * antepassado nem na janela. Sem contentor com scroll, não faz nada.
 */
export function scrollElementIntoContainer(
  element: HTMLElement | null | undefined,
  { block = "start", behavior = "auto", margin = 16 }: ScrollInContainerOptions = {},
): void {
  if (!element) return;
  const container = scrollableAncestor(element);
  if (!container) return;
  const box = element.getBoundingClientRect();
  const frame = container.getBoundingClientRect();
  const top =
    block === "start"
      ? container.scrollTop + (box.top - frame.top) - margin
      : container.scrollTop + (box.bottom - frame.bottom) + margin;
  const target = Math.max(0, top);
  if (typeof container.scrollTo === "function") {
    container.scrollTo({ top: target, behavior });
  } else {
    container.scrollTop = target;
  }
}
