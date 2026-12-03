/**
 * src/components/dashboard/roadmap/Connector.tsx
 *
 * O traço vertical tracejado que liga dois cartões do roadmap de lições.
 */

import React from "react";

/**
 * Desenha o traço entre cartões.
 *
 * `completed` pinta-o de verde, para o caminho já percorrido ficar distinto do
 * que falta; `tall` alonga-o de 4rem para 5rem, usado onde o cartão seguinte
 * fica mais afastado.
 */
export const Connector: React.FC<{ completed?: boolean; tall?: boolean }> = ({
  completed,
  tall,
}) => (
  <div
    className={`${tall ? "h-20" : "h-16"} w-px border-l-2 border-dashed mx-auto my-0 ${
      completed ? "border-emerald-500/40" : "border-white/8"
    }`}
  />
);
