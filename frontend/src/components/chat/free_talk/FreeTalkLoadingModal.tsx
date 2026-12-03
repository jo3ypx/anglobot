/**
 * src/components/chat/free_talk/FreeTalkLoadingModal.tsx
 *
 * Modal "a carregar chat" do free talk, mostrado até chegar a primeira
 * mensagem do bot. Fica aberto pelo menos `MODAL_LOADING_DURATION`, como os
 * modais de entrada das outras páginas de prática.
 */
import React, { useEffect, useState } from "react";
import { Modal, MODAL_LOADING_DURATION } from "../../common/Modal";
import { useTranslation } from "../../../hooks/i18n/useTranslation";

/** As três condições que decidem se o modal está à vista. */
interface FreeTalkLoadingModalProps {
  /** true na rota do free talk; fora dela, o modal nunca abre. */
  isFreeTalkMode: boolean;
  /** true enquanto ainda não há mensagens no chat. */
  hasNoMessages: boolean;
  /** true enquanto a primeira resposta do bot está a carregar. */
  isLoading: boolean;
}

/**
 * Abre enquanto o chat do free talk não tiver mensagens e ou a resposta
 * ainda estiver a carregar, ou o tempo mínimo ainda não tiver passado. O
 * contador arranca à entrada na rota e é cancelado ao sair.
 */
export const FreeTalkLoadingModal: React.FC<FreeTalkLoadingModalProps> = ({
  isFreeTalkMode,
  hasNoMessages,
  isLoading,
}) => {
  const { t } = useTranslation();
  const [minDurationPassed, setMinDurationPassed] = useState(false);

  useEffect(() => {
    if (!isFreeTalkMode) return;
    const timer = setTimeout(
      () => setMinDurationPassed(true),
      MODAL_LOADING_DURATION,
    );
    return () => clearTimeout(timer);
  }, [isFreeTalkMode]);

  return (
    <Modal
      isOpen={isFreeTalkMode && hasNoMessages && (isLoading || !minDurationPassed)}
      loading
      loadingTitle={t("loadingChat")}
    >
      <></>
    </Modal>
  );
};
