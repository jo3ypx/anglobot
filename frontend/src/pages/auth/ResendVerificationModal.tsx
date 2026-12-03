// src/pages/auth/ResendVerificationModal.tsx
//
// Modal para pedir um novo email de verificação, aberto na rota
// /register?resend=1. Com sucesso, mostra um alerta.
import { useState } from "react";
import { AtSign, Loader2 } from "lucide-react";
import { API_BASE_URL } from "../../lib/api";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { Modal } from "../../components/common/Modal";
import { AlertModal } from "../../components/common/AlertModal";
import { EmphasisedValue } from "../../components/common/EmphasisedValue";
import { apiErrorKey, fieldErrorKey, readApiError } from "../../lib/apiErrors";
import { AuthErrorBox } from "../../components/auth/AuthErrorBox";

/** Props do `ResendVerificationModal`. */
interface ResendVerificationModalProps {
  /** Modal visível. */
  isOpen: boolean;
  /** Fechar o modal. */
  onClose: () => void;
}

/**
 * Pede o email e manda reenviar a mensagem de verificação. Com sucesso, o
 * formulário dá lugar ao `AlertModal` de confirmação.
 */
export const ResendVerificationModal: React.FC<ResendVerificationModalProps> = ({
  isOpen,
  onClose,
}) => {
  const { t } = useTranslation();
  /** Email escrito no campo. */
  const [email, setEmail] = useState("");
  /** Erro do campo do email; undefined quando está válido. */
  const [emailError, setEmailError] = useState<string | undefined>();
  /** Erro do pedido, mostrado por cima do botão. */
  const [generalError, setGeneralError] = useState<string | null>(null);
  /** Há um pedido a decorrer. */
  const [isLoading, setIsLoading] = useState(false);
  /** O reenvio foi aceite — mostra o ecrã de confirmação. */
  const [isSent, setIsSent] = useState(false);
  // Código devolvido pelo servidor: "verification_resend_sent" (endereço
  // inexistente ou por confirmar, indistinguíveis de propósito) ou
  // "email_already_verified". É ele que escolhe o ecrã de confirmação — a
  // `message` do corpo vem só em inglês e não serve para mostrar.
  const [sentCode, setSentCode] = useState<string | null>(null);

  /** Erro do email (vazio ou com formato inválido), ou undefined se estiver bom. */
  const validateEmail = (value: string) => {
    if (!value) return t("emailRequired");
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) return t("emailInvalid");
    return undefined;
  };

  /** Valida o email e pede o reenvio da mensagem de verificação. */
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setGeneralError(null);
    const err = validateEmail(email);
    if (err) {
      setEmailError(err);
      return;
    }
    setIsLoading(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/auth/email-verify/resend/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim().toLowerCase() }),
      });
      if (!res.ok) {
        const body = await readApiError(res);
        setGeneralError(t(fieldErrorKey(body, "email") ?? apiErrorKey(body.code, "networkError")));
        return;
      }
      const data = await res.json().catch(() => ({}));
      setSentCode(typeof data.code === "string" ? data.code : null);
      setIsSent(true);
    } catch {
      setGeneralError(t("networkError"));
    } finally {
      setIsLoading(false);
    }
  };

  const closeEverything = () => {
    setIsSent(false);
    setSentCode(null);
    setEmail("");
    setGeneralError(null);
    onClose();
  };

  /** O endereço já estava confirmado: não foi enviada mensagem nenhuma. */
  const alreadyVerified = sentCode === "email_already_verified";

  return (
    <>
      <Modal
        isOpen={isOpen && !isSent}
        onClose={onClose}
        showCloseButton
        labelledBy="resend-verification-modal-title"
      >
        <header className="text-center mb-12">
          <h1 id="resend-verification-modal-title" className="auth-title-sm">
            {t("resendVerificationTitle")}
          </h1>
          <p className="auth-note-text">
            {t("resendVerificationSubtitle")}
          </p>
        </header>
        <AuthErrorBox message={generalError} />
        <form onSubmit={handleSubmit} className="space-y-6" noValidate>
          <div>
            <div className={`relative group ${emailError ? "mb-1" : ""}`}>
              <AtSign
                className="auth-input-icon-left"
                size={20}
              />
              <input
                type="text"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                onBlur={(e) => setEmailError(validateEmail(e.target.value))}
                onFocus={() => {
                  setEmailError(undefined);
                  setGeneralError(null);
                }}
                placeholder={t("yourEmailAddressPlaceholder")}
                autoComplete="email"
                aria-label={t("yourEmailAddressPlaceholder")}
                className={`w-full pl-14 pr-6 py-5 rounded-2xl border bg-white/5 text-white text-base outline-none transition-all focus:bg-white/10 placeholder:text-white/80 placeholder:italic shadow-inner ${
                  emailError
                    ? "border-red-500/60 focus:border-red-500"
                    : "border-white/40 focus:border-white/40"
                }`}
              />
            </div>
            {emailError && (
              <p className="auth-error-text">
                {emailError}
              </p>
            )}
          </div>
          <button
            type="submit"
            disabled={isLoading}
            className="min-h-11 min-w-11 auth-btn-white transition-all active:scale-[0.97] hover:bg-indigo-50 shadow-xl disabled:opacity-50"
          >
            {isLoading ? (
              <span className="flex items-center justify-center gap-2">
                <Loader2 size={16} className="animate-spin" />
                {t("sending")}
              </span>
            ) : (
              t("sendVerificationLink")
            )}
          </button>
        </form>
      </Modal>

      <AlertModal
        isOpen={isOpen && isSent}
        onClose={closeEverything}
        variant="success"
        title={alreadyVerified ? t("emailAlreadyVerifiedTitle") : t("checkYourInbox")}
        body={
          alreadyVerified ? (
            <>
              {t("emailAlreadyVerifiedBodyBefore")}{" "}
              <EmphasisedValue>{email}</EmphasisedValue>{" "}
              {t("emailAlreadyVerifiedBodyAfter")}
            </>
          ) : (
            <>
              {t("ifAccountExistsResend")}{" "}
              <EmphasisedValue>{email}</EmphasisedValue>
              {", "}
              {t("checkInboxResendBody")}
            </>
          )
        }
        cta={{ label: t("backToLogin"), onClick: closeEverything }}
      />
    </>
  );
};
