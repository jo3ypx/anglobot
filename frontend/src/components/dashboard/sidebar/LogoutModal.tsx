/**
 * src/components/dashboard/sidebar/LogoutModal.tsx
 *
 * Modal de confirmação de logout aberto pelo Sidebar. Não tem hook próprio: o
 * estado (isOpen/loading) vive no Sidebar.tsx e chega aqui por prop.
 */

import React from "react";
import { LogOut } from "lucide-react";
import { Modal } from "../../common/Modal";
import { useTranslation } from "../../../hooks/i18n/useTranslation";

/** O que o modal precisa para se desenhar. */
interface LogoutModalProps {
  /** O modal está à vista. */
  isOpen: boolean;
  /** O logout está a decorrer: os dois botões ficam inactivos e o modal passa a mostrar o carregamento. */
  loading: boolean;
  /** Confirma o logout. */
  onConfirm: () => void;
  /** Desiste; é também o que o clique fora do modal chama. */
  onCancel: () => void;
}

/**
 * Ícone vermelho, pergunta, explicação e dois botões empilhados. Enquanto o
 * logout decorre, o clique fora do modal não o fecha.
 */
export const LogoutModal: React.FC<LogoutModalProps> = ({
  isOpen,
  loading,
  onConfirm,
  onCancel,
}) => {
  const { t } = useTranslation();

  return (
    <Modal
      isOpen={isOpen}
      onClose={() => !loading && onCancel()}
      loading={loading}
      loadingTitle={t("logout") + "..."}
      labelledBy="logout-modal-title"
    >
      <div className="centered-block-lg">
        <div className="icon-badge-lg-red">
          <LogOut size={26} className="text-red-300" />
        </div>
        <div className="space-y-2">
          <h2
            id="logout-modal-title"
            className="section-title"
          >
            {t("logout")}?
          </h2>
          <p className="text-white/80 text-sm leading-relaxed">
            {t("logoutConfirmBody")}
          </p>
        </div>
        <div className="flex flex-col w-full gap-3 mt-2">
          <button
            onClick={onConfirm}
            disabled={loading}
            className="w-full py-4 bg-red-800 hover:bg-red-800 text-white font-black rounded-2xl uppercase text-xs tracking-widest active:scale-95 transition-all disabled:opacity-50"
          >
            {t("logout")}
          </button>
          <button
            onClick={onCancel}
            disabled={loading}
            className="w-full py-4 bg-white/5 text-white/80 font-bold rounded-2xl uppercase text-xs tracking-widest hover:bg-white/10 transition-all disabled:opacity-50"
          >
            {t("cancel")}
          </button>
        </div>
      </div>
    </Modal>
  );
};
