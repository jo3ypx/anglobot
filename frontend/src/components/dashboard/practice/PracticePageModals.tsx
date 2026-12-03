/**
 * src/components/dashboard/practice/PracticePageModals.tsx
 *
 * Entrada e saída das páginas do Practice, igual em todas elas.
 *
 * Cada cartão do Practice abre uma página própria. Este componente dá-lhes os
 * dois modais de carregamento — um enquanto a página carrega, outro enquanto
 * sai — com o nome do cartão no texto.
 *
 * Uso (com o hook de hooks/dashboard/practice/usePracticePageExit.ts):
 *   const { leaving, leave } = usePracticePageExit();
 *   <PracticePageModals card={t("myGrammar")} entering={loading} leaving={leaving} />
 *   <button onClick={() => leave("/dashboard/practice")}>…</button>
 */
import React from "react";
import { Modal } from "../../common/Modal";
import { useTranslation } from "../../../hooks/i18n/useTranslation";

/**
 * Dois modais só de carregamento, nunca abertos ao mesmo tempo: o de entrada
 * cede ao de saída assim que `leaving` fica a true. O nome do cartão entra no
 * texto pelo marcador {card}.
 */
export const PracticePageModals: React.FC<{
  /** Nome do cartão, já traduzido ("A Minha Gramática"). */
  card: string;
  /** A página está a carregar. */
  entering: boolean;
  /** A página está a sair. */
  leaving: boolean;
}> = ({ card, entering, leaving }) => {
  const { t } = useTranslation();
  return (
    <>
      <Modal
        isOpen={entering && !leaving}
        loading={true}
        loadingTitle={t("practicePageEntering").replace("{card}", card)}
      >
        <></>
      </Modal>
      <Modal
        isOpen={leaving}
        loading={true}
        loadingTitle={t("practicePageLeaving").replace("{card}", card)}
      >
        <></>
      </Modal>
    </>
  );
};
