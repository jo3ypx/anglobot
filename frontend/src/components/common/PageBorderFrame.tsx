/**
 * src/components/common/PageBorderFrame.tsx
 *
 * Moldura de página: uma caixa única com a mesma borda do chat
 * (border border-white/10 rounded-2xl), a envolver o ecrã inteiro.
 *
 * Usada pelas páginas do Practice montadas em App.tsx fora do Outlet de
 * Dashboard.tsx (sem Sidebar). Dashboard.tsx e OnboardingLayout.tsx aplicam a
 * mesma borda no seu próprio app-shell-content.
 */
import React from "react";

/**
 * Envolve o conteúdo na moldura.
 *
 * `h-screen` mais `overflow-y-auto` no elemento de dentro fazem a borda cobrir
 * exactamente o ecrã e o scroll acontecer dentro da caixa, como no Dashboard,
 * no OnboardingLayout e no chat.
 */
const PageBorderFrame: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => (
  <div className="h-screen w-full p-3">
    <main id="conteudo" className="block h-full w-full border border-white/10 rounded-2xl overflow-y-auto custom-scrollbar">
      {children}
    </main>
  </div>
);

export default PageBorderFrame;
