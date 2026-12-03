// src/pages/password_recovery/RequestForm.tsx
//
// Primeiro passo da recuperação de password: pedir o link por email. Com
// sucesso, chama `onSuccess(email)`.

import { useState } from "react";
import { Mail, ShieldCheck, Loader2 } from "lucide-react";
import { CaptchaField } from "../auth/CaptchaField";
import { API_BASE_URL } from "../../lib/api";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { apiErrorKey, fieldErrorKey, readApiError } from "../../lib/apiErrors";
import { AuthErrorBox } from "../../components/auth/AuthErrorBox";

/** Props do `RequestForm`. */
interface RequestFormProps {
  /** Chamado com o email para onde o link foi pedido. */
  onSuccess: (email: string) => void;
}

/**
 * Campo do email e hCaptcha, e o pedido do link de recuperação. Quem mostra o
 * ecrã de sucesso é o modal que envolve este formulário.
 */
export const RequestForm: React.FC<RequestFormProps> = ({ onSuccess }) => {
  /** Email escrito no campo. */
  const [email, setEmail] = useState("");
  /** Erro do campo do email; undefined quando está válido. */
  const [emailError, setEmailError] = useState<string | undefined>();
  /** Token do hCaptcha; sem ele o pedido não é feito. */
  const [hcaptchaToken, setHcaptchaToken] = useState<string | null>(null);
  // O desafio do hCaptcha só é montado a partir daqui (pages/auth/CaptchaField.tsx).
  // Fica armado ao primeiro foco em qualquer campo do formulário: quem vai
  // submeter passa sempre por aí, e quem só abriu a página não paga o pedido
  // a hcaptcha.com.
  const [captchaArmed, setCaptchaArmed] = useState(false);

  /** Há um pedido a decorrer. */
  const [isLoading, setIsLoading] = useState(false);
  /** Erro do pedido, mostrado por cima do botão. */
  const [generalError, setGeneralError] = useState<string | null>(null);
  const { t, lang } = useTranslation();

  const validateEmail = (value: string): string | undefined => {
    if (!value.trim()) return t("emailRequired");
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) return t("emailInvalid");
    return undefined;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setGeneralError(null);

    const err = validateEmail(email);
    if (err) {
      setEmailError(err);
      return;
    }

    if (!hcaptchaToken) {
      setGeneralError(t("completeCaptcha"));
      return;
    }

    setIsLoading(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/auth/password-reset/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: email.trim().toLowerCase(),
          hcaptcha_token: hcaptchaToken,
        }),
      });
      if (!res.ok) {
        const body = await readApiError(res);
        setGeneralError(t(fieldErrorKey(body, "email") ?? apiErrorKey(body.code, "networkError")));
        return;
      }
      // Anti-enumeração: o backend devolve sempre 200 com a mesma
      // mensagem, quer o email exista ou não — só chega aqui em caso
      // de sucesso REAL do pedido (não confundir "email não existe",
      // que também é 200 de propósito, com um erro de facto).
      onSuccess(email.trim());
    } catch {
      // Falha de rede a sério (servidor inalcançável, CORS, etc.) —
      // esta sim é uma falha real, mostra-se ao utilizador em vez de
      // fingir sucesso.
      setGeneralError(t("networkError"));
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <>
      <header className="text-center mb-12">
        <div className="flex justify-center mb-8">
          <div className="w-24 h-24 bg-white/5 border border-white/25 rounded-[2rem] flex items-center justify-center text-white/80">
            <ShieldCheck size={48} />
          </div>
        </div>
        <h1 className="auth-title">
          {t("recoveryTitle")}
        </h1>
        <p className="auth-microcopy">
          {t("recoverySubtitle")}
        </p>
      </header>

      <AuthErrorBox message={generalError} />

      <form
        onSubmit={handleSubmit}
        onFocusCapture={() => setCaptchaArmed(true)}
        className="space-y-6"
        noValidate
      >
        <div>
          <div className="relative group">
            <Mail
              className="auth-input-icon-left"
              size={22}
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
              placeholder={t("registeredEmailPlaceholder")}
              autoComplete="email"
              aria-label={t("registeredEmailPlaceholder")}
              aria-invalid={!!emailError}
              aria-describedby={emailError ? "recovery-email-error" : undefined}
              className={`w-full pl-14 pr-6 py-5 rounded-2xl border bg-white/5 text-white text-base outline-none transition-all focus:bg-white/10 placeholder:text-white/80 placeholder:italic shadow-inner ${
                emailError
                  ? "border-red-500/60 focus:border-red-500"
                  : "border-white/40 focus:border-white/40"
              }`}
            />
          </div>
          {emailError && (
            <p id="recovery-email-error" className="auth-error-text">
              {emailError}
            </p>
          )}
        </div>

        {/* O desafio é montado só depois de a pessoa mexer no formulário, e
            vem num pedaço à parte (pages/auth/CaptchaField.tsx). */}
        <CaptchaField lang={lang} armed={captchaArmed} onToken={setHcaptchaToken} />

        <button
          type="submit"
          disabled={isLoading || !hcaptchaToken}
          className="min-h-11 min-w-11 auth-btn-white transition-all active:scale-[0.97] hover:bg-indigo-50 shadow-xl disabled:opacity-50"
        >
          {isLoading ? (
            <div className="flex items-center justify-center gap-3">
              <Loader2 size={18} className="animate-spin" />
              <span>{t("sendingLink")}</span>
            </div>
          ) : (
            t("sendRecoveryLink")
          )}
        </button>
      </form>
    </>
  );
};
