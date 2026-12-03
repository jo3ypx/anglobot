/**
 * src/hooks/chat/useWideLayout.ts
 *
 * true com a janela a partir de WIDE_LAYOUT_MIN_WIDTH px: a conversa ao lado da
 * tarefa (lição com guião e aula do Practice) fica numa coluna à direita em vez
 * de uma folha por cima da caixa de texto, e a barra dos steps da lição mostra
 * os nomes.
 */
import { useEffect, useState } from "react";

/** Largura mínima da janela, em px, para o layout largo. */
const WIDE_LAYOUT_MIN_WIDTH = 1024;

/**
 * Devolve se a janela está larga e acompanha os redimensionamentos. O valor
 * inicial é medido logo na primeira renderização, para o layout não começar
 * estreito e saltar.
 */
export function useWideLayout(): boolean {
  const [isWide, setIsWide] = useState(() => window.innerWidth >= WIDE_LAYOUT_MIN_WIDTH);

  useEffect(() => {
    const check = () => setIsWide(window.innerWidth >= WIDE_LAYOUT_MIN_WIDTH);
    window.addEventListener("resize", check);
    return () => window.removeEventListener("resize", check);
  }, []);

  return isWide;
}
