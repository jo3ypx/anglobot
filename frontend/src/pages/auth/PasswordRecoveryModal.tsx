// src/pages/auth/PasswordRecoveryModal.tsx
//
// Modal de recuperação de password, em dois passos: "request" (pedir o email)
// e "confirm" (definir a nova password com o token). Abre pelo link
// "Esqueci-me da password" em LoginFields.tsx (token=null, começa em "request")
// e por AuthHome.tsx quando a rota é /password-reset/:token (começa em
// "confirm"). Os formulários vivem em pages/password_recovery/
// (RequestForm.tsx, ConfirmForm.tsx) e o ecrã de sucesso é o AlertModal
// partilhado, cujo "cta" fecha os dois modais (ver closeEverything).
import { useState } from "react";
import { Modal } from "../../components/common/Modal";
import { AlertModal } from "../../components/common/AlertModal";
import { EmphasisedValue } from "../../components/common/EmphasisedValue";
import { RequestForm } from "../password_recovery/RequestForm";
import { ConfirmForm } from "../password_recovery/ConfirmForm";
import { useTranslation } from "../../hooks/i18n/useTranslation";

/** Props do `PasswordRecoveryModal`. */
interface PasswordRecoveryModalProps {
  /** Modal visível. */
  isOpen: boolean;
  /** Fechar o modal. */
  onClose: () => void;
  // Presente quando se chega via /password-reset/:token (link do
  // email) — começa logo no passo de confirmação, salta o pedido.
  token?: string | null;
}

/** Ecrã de sucesso a mostrar: link enviado, password mudada, ou nenhum. */
type SuccessKind = "sent" | "updated" | null;

/**
 * Mostra o passo do pedido ou o da confirmação, conforme haja token, e
 * substitui-o pelo `AlertModal` de sucesso quando o passo termina bem.
 */
export const PasswordRecoveryModal: React.FC<PasswordRecoveryModalProps> = ({
  isOpen,
  onClose,
  token,
}) => {
  const { t } = useTranslation();
  /** Ecrã de sucesso visível; null mantém o formulário. */
  const [successKind, setSuccessKind] = useState<SuccessKind>(null);
  /** Email para onde o link foi enviado, mostrado no ecrã de sucesso. */
  const [sentToEmail, setSentToEmail] = useState("");

  // Fecha o AlertModal de sucesso E o modal de recuperação de uma vez
  // — "voltar ao login" aqui não é uma navegação, é só fechar tudo e
  // ficar na mesma AuthHome, já a mostrar o toggle Login/Registo.
  const closeEverything = () => {
    setSuccessKind(null);
    onClose();
  };

  return (
    <>
      <Modal
        isOpen={isOpen && !successKind}
        onClose={onClose}
        showCloseButton
        labelledBy="password-recovery-modal-title"
      >
        <div id="password-recovery-modal-title" className="sr-only">
          {token ? t("newPasswordTitle") : t("recoveryTitle")}
        </div>
        {token ? (
          <ConfirmForm token={token} onSuccess={() => setSuccessKind("updated")} />
        ) : (
          <RequestForm onSuccess={(email) => {
            setSentToEmail(email);
            setSuccessKind("sent");
          }} />
        )}
      </Modal>

      <AlertModal
        isOpen={successKind === "sent"}
        onClose={closeEverything}
        variant="success"
        title={t("checkYourInbox")}
        body={
          <>
            {t("ifAccountExistsResend")}{" "}
            <EmphasisedValue>{sentToEmail}</EmphasisedValue>
            {", "}
            {t("checkInboxRecoveryBody")}
          </>
        }
        cta={{ label: t("backToLogin"), onClick: closeEverything }}
      />

      <AlertModal
        isOpen={successKind === "updated"}
        onClose={closeEverything}
        variant="success"
        title={t("passwordUpdatedTitle")}
        body={t("passwordUpdatedBody")}
        cta={{ label: t("goToLogin"), onClick: closeEverything }}
      />
    </>
  );
};
