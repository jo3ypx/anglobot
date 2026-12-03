/**
 * src/components/common/EmphasisedValue.tsx
 *
 * Destaca um valor escolhido pelo utilizador — o endereço de email nos
 * modais da autenticação, a língua de destino no modal do primeiro passo do
 * onboarding — dentro de uma frase corrida, para se distinguir do texto à
 * volta.
 *
 * Usa a cor de acção da aplicação (indigo) e negrito. O `break-all` evita que
 * um valor comprido alargue o modal; o `dir="ltr"` mantém um endereço com a
 * ordem correcta em qualquer língua da interface.
 *
 * Não leva `<strong>`: o destaque é uma distinção visual e não uma ênfase de
 * significado, e um leitor de ecrã não deve anunciar o valor com mais peso
 * do que o resto da frase.
 */
import React from "react";

/** Props do `EmphasisedValue`. */
interface EmphasisedValueProps {
  /** O valor a destacar, tal como o utilizador o escreveu ou escolheu. */
  children: React.ReactNode;
}

/** Desenha o valor destacado, em indigo e negrito, dentro da frase. */
export const EmphasisedValue: React.FC<EmphasisedValueProps> = ({ children }) => (
  <span dir="ltr" className="font-bold text-indigo-300 break-all">
    {children}
  </span>
);
