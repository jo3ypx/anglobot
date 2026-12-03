// src/pages/auth/EmailVerifyModal.tsx
//
// Modal da verificação de email, aberto na rota /email-verify/:token. Verifica o
// token ao montar e mostra um alerta com o resultado: a verificar, sucesso, link
// expirado, já usado ou inválido.
import { useEffect, useRef, useState } from "react";
import { Loader2, MailX, ShieldCheck, ShieldX } from "lucide-react";
import { API_BASE_URL } from "../../lib/api";
import { useAuth } from "@/hooks/auth/useAuth";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { AlertModal } from "../../components/common/AlertModal";

/** Resultado do pedido de verificação; decide qual dos cinco modais aparece. */
type VerifyState = "verifying" | "success" | "expired" | "used" | "invalid";

/** Props do `EmailVerifyModal`. */
interface EmailVerifyModalProps {
  /** Modal visível. */
  isOpen: boolean;
  /** Fechar o modal. */
  onClose: () => void;
  /** Token do link recebido por email, vindo da rota. */
  token: string;
  // AuthHome.tsx decide o destino real (onboarding/dashboard vs
  // toggle de login) — este modal só pede a navegação, não a faz.
  onContinueAuthenticated: () => void;
  /** Pedido de ir para o formulário de login. */
  onGoToLogin: () => void;
  /** Pedido de ir para o ecrã de reenvio do email de verificação. */
  onGoToRegisterResend: () => void;
}

/**
 * Pede a verificação do token ao abrir e mostra o `AlertModal` do estado em
 * que ficou. A acção oferecida no sucesso depende de haver ou não sessão
 * iniciada.
 */
export const EmailVerifyModal: React.FC<EmailVerifyModalProps> = ({
  isOpen,
  onClose,
  token,
  onContinueAuthenticated,
  onGoToLogin,
  onGoToRegisterResend,
}) => {
  const { isAuthenticated } = useAuth();
  const { t } = useTranslation();
  const [state, setState] = useState<VerifyState>("verifying");
  const hasVerified = useRef<string | null>(null);

  useEffect(() => {
    if (!isOpen || !token) return;
    if (hasVerified.current === token) return;
    hasVerified.current = token;
    setState("verifying");

    const verify = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/auth/email-verify/${token}/`);
        const data = await res.json();

        if (res.ok) {
          setState("success");
          return;
        }

        const code = data?.code;
        if (code === "link_expired") setState("expired");
        else if (code === "link_used") setState("used");
        else setState("invalid");
      } catch {
        setState("invalid");
      }
    };

    verify();
  }, [isOpen, token]);

  const handleContinue = () => {
    if (isAuthenticated) onContinueAuthenticated();
    else onGoToLogin();
  };

  const CONTENT: Record<
    VerifyState,
    {
      icon: React.ReactNode;
      iconBg: string;
      variant: "warning" | "success";
      title: string;
      body: string;
      cta?: { label: string; onClick: () => void } | null;
      secondaryCta?: { label: string; onClick: () => void };
    }
  > = {
    verifying: {
      icon: <Loader2 size={26} className="animate-spin text-indigo-300" />,
      iconBg: "icon-badge-lg",
      variant: "warning",
      title: t("verifyingEmail"),
      body: t("verifyingEmailBody"),
      cta: null,
    },
    success: {
      icon: <ShieldCheck size={26} className="text-emerald-300" />,
      iconBg: "icon-badge-lg-emerald",
      variant: "success",
      title: t("emailVerifiedTitle"),
      body: isAuthenticated ? t("emailVerifiedBodyAuth") : t("emailVerifiedBodyGuest"),
      cta: {
        label: isAuthenticated ? t("continueSetup") : t("loginButton"),
        onClick: handleContinue,
      },
    },
    expired: {
      icon: <MailX size={26} className="text-amber-300" />,
      iconBg: "icon-badge-lg-amber",
      variant: "warning",
      title: t("linkExpiredTitle"),
      body: t("linkExpiredBody"),
      cta: { label: t("requestNewLink"), onClick: onGoToRegisterResend },
    },
    used: {
      icon: <ShieldCheck size={26} className="text-white/80" />,
      iconBg: "icon-badge-lg-neutral",
      variant: "warning",
      title: t("alreadyVerifiedTitle"),
      body: t("alreadyVerifiedBody"),
      cta: { label: t("loginButton"), onClick: onGoToLogin },
    },
    invalid: {
      icon: <ShieldX size={26} className="text-red-300" />,
      iconBg: "icon-badge-lg-red",
      variant: "warning",
      title: t("invalidLinkTitle"),
      body: t("invalidLinkBody"),
      cta: { label: t("goToRegister"), onClick: onGoToRegisterResend },
      secondaryCta: { label: t("loginButton"), onClick: onGoToLogin },
    },
  };

  const content = CONTENT[state];

  return (
    <AlertModal
      isOpen={isOpen}
      onClose={onClose}
      variant={content.variant}
      icon={content.icon}
      iconBg={content.iconBg}
      title={content.title}
      body={content.body}
      cta={content.cta}
      secondaryCta={content.secondaryCta}
    />
  );
};
