/**
 * src/pages/dashboard/Dashboard.tsx
 *
 * A moldura do dashboard: a barra lateral, o fundo e o Outlet onde entram as
 * páginas de lições, Practice e perfil. Em ecrã pequeno a barra lateral abre
 * por um botão de menu.
 *
 * O Outlet tem a sua própria barreira de Suspense. As páginas são carregadas à
 * parte (App.tsx), e sem esta barreira uma que ainda não tivesse chegado
 * suspendia na do topo, que envolve as rotas todas: a moldura e a barra lateral
 * saíam do ecrã com ela e a app piscava em branco a cada mudança de separador.
 * Aqui suspende só a área do conteúdo.
 *
 * Os pedaços das páginas vizinhas são pedidos com o browser parado
 * (`prefetchDashboard`), para a mudança seguinte já os ter em cache.
 */
import React, { Suspense, useEffect, useState } from "react";
import { Outlet, useNavigate, useLocation } from "react-router-dom";
import { AnimatePresence } from "framer-motion";
import { Menu } from "lucide-react";
import Sidebar from "../../components/dashboard/Sidebar";
import MeshBackground from "../../components/common/MeshBackground";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { prefetchDashboard } from "../../lib/pageChunks";

/** A moldura do dashboard: a barra lateral, o fundo e o Outlet das páginas. */
const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { t } = useTranslation();
  const [isSidebarOpen, setSidebarOpen] = useState(false);

  useEffect(prefetchDashboard, []);

  const pathSegments = location.pathname.split("/").filter(Boolean);
  // Se estamos em /dashboard/practice/* mantém "practice" activo na sidebar
  const currentPath =
    pathSegments[1] === "practice"
      ? "practice"
      : pathSegments[pathSegments.length - 1] || "lessons";

  return (
    <MeshBackground>
      <div className="app-shell">
        {/* O botão hambúrguer só aparece se a sidebar estiver fechada */}
        {!isSidebarOpen && (
          <button
            id="sidebar-menu-button"
            onClick={() => setSidebarOpen(true)}
            aria-label={t("openMenu")}
            aria-expanded={false}
            className="lg:hidden fixed top-6 left-6 z-[40] p-3 bg-indigo-700 rounded-2xl text-white shadow-xl active:scale-95 transition-all"
          >
            <Menu size={24} />
          </button>
        )}

        <Sidebar
          activeTab={currentPath}
          setActiveTab={(tab) => navigate(`/dashboard/${tab.toLowerCase()}`)}
          isSidebarOpen={isSidebarOpen}
          setSidebarOpen={setSidebarOpen}
        />

        <main id="conteudo" className="flex-1 relative overflow-hidden p-3">
          {/* Mesma borda do chat (border border-white/10 rounded-2xl), numa
              caixa só, a envolver a área à direita da Sidebar; o PageHeader
              vive dentro do conteúdo. A mesma estrutura está em
              OnboardingLayout.tsx.

              O `pt-20` do conteúdo é a folga do botão hambúrguer, que ocupa
              dos 24 aos 72 píxeis do topo: 80 deixam-lhe 8 de margem. Sai ao
              `lg`, que é onde o botão desaparece — e é também ao `lg` que as
              páginas mudam a sua própria margem, para os dois degraus
              acontecerem ao mesmo tempo. */}
          <div className="h-full border border-white/10 rounded-2xl overflow-hidden">
            <div className="app-shell-content custom-scrollbar h-full">
              <div className="max-w-5xl mx-auto">
                <Suspense fallback={null}>
                  {pathSegments[1] === "practice" && pathSegments.length > 2 ? (
                    <div className="w-full pt-20 lg:pt-0">
                      <Outlet />
                    </div>
                  ) : (
                    <AnimatePresence mode="wait">
                      <div key={location.pathname} className="w-full pt-20 lg:pt-0">
                        <Outlet />
                      </div>
                    </AnimatePresence>
                  )}
                </Suspense>
              </div>
            </div>
          </div>
        </main>
      </div>
    </MeshBackground>
  );
};

export default Dashboard;
