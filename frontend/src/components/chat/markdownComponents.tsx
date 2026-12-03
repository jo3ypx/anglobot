/**
 * src/components/chat/markdownComponents.tsx
 *
 * Configuração de renderização de markdown das bolhas do chat. Vive num
 * ficheiro próprio para ChatMessage.tsx e ChatInterface.tsx a importarem os
 * dois daqui, sem um depender do outro.
 */
import React from "react";

/**
 * Substituições de elementos passadas ao renderizador de markdown do chat.
 * Só redefine `strong`: o texto entre asteriscos sai a índigo e em peso máximo,
 * que é como o bot destaca palavras dentro de uma resposta. Todos os outros
 * elementos ficam com a renderização por omissão.
 */
export const MARKDOWN_COMPONENTS = {
  strong: (props: React.HTMLAttributes<HTMLElement>) => (
    <strong className="text-indigo-300 font-black" {...props} />
  ),
};
