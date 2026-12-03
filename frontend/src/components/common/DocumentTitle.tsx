/**
 * src/components/common/DocumentTitle.tsx
 *
 * Duas coisas de acessibilidade que valem para a app inteira:
 *
 * - `DocumentTitle`: o título do separador diz a página ("Perfil — AngloBot",
 *   "Vocabulary — AngloBot"), traduzido, para o leitor de ecrã dizer onde se
 *   está ao mudar de página. Montado uma vez em App.tsx, dentro do router.
 *   Além das mudanças de rota do router, segue também as mudanças de URL
 *   feitas directamente no histórico do browser, avisadas por
 *   `notifyUrlChanged` (lib/urlChange.ts — o free talk aberto a partir do hub
 *   do Practice) e o `popstate`.
 * - `SkipLink`: *Saltar para o conteúdo*, o primeiro elemento focável,
 *   invisível até receber o foco; leva o foco ao `<main>` da página (o do
 *   Dashboard, do chat, do onboarding ou da moldura das páginas do Practice).
 */
import React, { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { APP_NAME, pageTitleFor } from "../../lib/pageTitle";
import { URL_CHANGED_EVENT } from "../../lib/urlChange";

/**
 * Não desenha nada: só escreve o `document.title` a cada mudança de página ou
 * de língua. Uma rota sem nome de página fica só com o nome da aplicação.
 */
export const DocumentTitle: React.FC = () => {
  const { pathname } = useLocation();
  const { t, lang } = useTranslation();
  /** Caminho de que o título é feito: o do router ou o do histórico do browser. */
  const [path, setPath] = useState(pathname);

  // Mudança de rota do router.
  useEffect(() => {
    const run = () => setPath(pathname);
    run();
  }, [pathname]);

  // Mudança de URL feita fora do router (pushState/replaceState à mão) e
  // navegação pelo histórico nativo.
  useEffect(() => {
    const sync = () => setPath(window.location.pathname);
    window.addEventListener(URL_CHANGED_EVENT, sync);
    window.addEventListener("popstate", sync);
    return () => {
      window.removeEventListener(URL_CHANGED_EVENT, sync);
      window.removeEventListener("popstate", sync);
    };
  }, []);

  useEffect(() => {
    const title = pageTitleFor(path, t);
    document.title = title ? `${title} | ${APP_NAME}` : APP_NAME;
  }, [path, t, lang]);
  return null;
};

/**
 * Âncora que, em vez de saltar pelo `href`, procura o `<main>` da página,
 * torna-o focável se ainda não for, e dá-lhe o foco. Sem `<main>` na página,
 * o clique segue o `href` normalmente.
 */
export const SkipLink: React.FC = () => {
  const { t } = useTranslation();
  const skip = (event: React.MouseEvent<HTMLAnchorElement>) => {
    const main = document.querySelector("main");
    if (!main) return;
    event.preventDefault();
    if (!main.hasAttribute("tabindex")) main.setAttribute("tabindex", "-1");
    main.focus();
  };
  return (
    <a
      href="#conteudo"
      onClick={skip}
      className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-300 focus:rounded-xl focus:bg-indigo-700 focus:px-4 focus:py-3 focus:text-sm focus:font-bold focus:text-white"
    >
      {t("skipToContent")}
    </a>
  );
};
