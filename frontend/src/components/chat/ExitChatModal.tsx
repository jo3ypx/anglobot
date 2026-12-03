/**
 * src/components/chat/ExitChatModal.tsx
 *
 * Modal de confirmação de saída do chat. Com `canDismiss` a false (conversa
 * do free talk bloqueada), não tem botão para continuar nem fecha com
 * Escape: a única opção é sair.
 */
import React from "react";
import { AlertCircle } from "lucide-react";
import { Modal } from "../common/Modal";
import { useTranslation } from "../../hooks/i18n/useTranslation";

/** O que o modal precisa para se desenhar. */
interface ExitChatModalProps {
  /** O modal está à vista. */
  isOpen: boolean;
  /** true enquanto decorre a animação de saída depois de confirmar. */
  loading: boolean;
  /** Textos do modal para o modo actual (ver `useExitModal`). */
  copy: { title: string; body: string; confirm: string };
  /** false esconde o botão para continuar e impede fechar o modal. */
  canDismiss: boolean;
  /** Confirma a saída. */
  onConfirm: () => void;
  /** Desiste de sair; só é alcançável com `canDismiss` a true. */
  onDismiss: () => void;
}

/**
 * Ícone de aviso, os textos recebidos e o botão de confirmar; o de continuar
 * só aparece com `canDismiss`. O clique fora do modal nunca o fecha, e sem
 * `canDismiss` o Escape também não, porque o modal fica sem `onClose`.
 */
export const ExitChatModal: React.FC<ExitChatModalProps> = ({
  isOpen,
  loading,
  copy,
  canDismiss,
  onConfirm,
  onDismiss,
}) => {
  const { t } = useTranslation();
  return (
    <Modal
      isOpen={isOpen}
      onClose={canDismiss ? onDismiss : undefined}
      closeOnOverlayClick={false}
      loading={loading}
      loadingTitle={t("leavingEllipsis")}
      labelledBy="exit-modal-title"
    >
      <div className="centered-block-md">
        <div className="warning-icon-wrap">
          <AlertCircle size={28} className="text-amber-300" />
        </div>
        <h2
          id="exit-modal-title"
          className="section-title"
        >
          {copy.title}
        </h2>
        <p className="text-white/80 text-base leading-relaxed max-w-sm">
          {copy.body}
        </p>
        <div className="flex flex-col w-full gap-3 mt-2">
          <button
            onClick={onConfirm}
            className="min-h-11 min-w-11 cta-btn-secondary"
          >
            {copy.confirm}
          </button>
          {canDismiss && (
            <button
              onClick={onDismiss}
              className="min-h-11 min-w-11 cta-btn-primary"
            >
              {t("keepGoing")}
            </button>
          )}
        </div>
      </div>
    </Modal>
  );
};
