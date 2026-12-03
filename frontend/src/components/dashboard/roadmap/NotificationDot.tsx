/**
 * src/components/dashboard/roadmap/NotificationDot.tsx
 *
 * Ponto de notificação por cima de um botão-recurso do roadmap, quando há algo
 * que o utilizador ainda não viu (StepCard.tsx lê `viewed_step_resources` do
 * progresso para decidir). Puramente visual: quem decide se aparece é o
 * chamador.
 */
import React from "react";

/**
 * Desenha dois círculos sobrepostos no canto superior direito do elemento que
 * o contém: um que pulsa e desvanece, e um fixo por cima. Fica `aria-hidden`
 * porque o texto do botão já diz o que há para ver.
 *
 * `className` acrescenta classes ao elemento exterior, para quem o usa poder
 * corrigir a posição.
 */
export const NotificationDot: React.FC<{ className?: string }> = ({
  className = "",
}) => (
  <span
    className={`absolute -top-1.5 -right-1.5 flex h-3.5 w-3.5 ${className}`}
    aria-hidden="true"
  >
    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75" />
    <span className="relative inline-flex rounded-full h-3.5 w-3.5 bg-rose-500 border border-rose-300/50" />
  </span>
);
