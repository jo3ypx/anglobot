/**
 * src/components/chat/TypingIndicator.tsx
 *
 * Três pontos animados mostrados no chat enquanto se espera pela resposta
 * do bot.
 */
import React from "react";

/**
 * A bolha de espera. Os três pontos saltam com o mesmo ciclo de animação
 * desfasado em 0,15 s entre si, o que dá a onda da esquerda para a direita.
 * Não recebe propriedades: quem decide se aparece é quem a desenha.
 */
export const TypingIndicator: React.FC = () => (
  <div className="flex items-start gap-4 animate-in fade-in duration-300">
    <div className="flex items-center space-x-2 p-5 rounded-4xl bg-white/5 border border-white/10 min-w-20 justify-center shadow-md">
      <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce [animation-delay:-0.3s]" />
      <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce [animation-delay:-0.15s]" />
      <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce" />
    </div>
  </div>
);
