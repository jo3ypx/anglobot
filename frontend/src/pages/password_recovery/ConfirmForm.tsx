// src/pages/password_recovery/ConfirmForm.tsx
//
// Segundo passo da recuperação de password: nova password e confirmação, com o
// token do link. Com sucesso, chama `onSuccess()`.

import { useState } from "react";
import { Lock, Eye, EyeOff, Loader2 } from "lucide-react";
import { API_BASE_URL } from "../../lib/api";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { fieldErrorKey, readApiError } from "../../lib/apiErrors";
import { FieldRequirements } from "../../components/common/FieldRequirements";
import { AuthErrorBox } from "../../components/auth/AuthErrorBox";
import {
  passwordRequirements,
  passwordRuleErrorKey,
  passwordStrength,
  PASSWORD_RULES_NOTE_KEY,
} from "../../lib/passwordRules";

/** Chave do texto de cada erro do link de recuperação. */
const RESET_LINK_ERROR_KEYS: Record<string, string> = {
  link_expired: "resetLinkExpired",
  link_used: "resetLinkUsed",
};

/** Props do `ConfirmForm`. */
interface ConfirmFormProps {
  /** Token do link de recuperação recebido por email. */
  token: string;
  /** Chamado quando a password foi mudada; quem mostra o sucesso é o modal. */
  onSuccess: () => void;
}

/**
 * Campos da password nova e da confirmação, com a lista de requisitos, e o
 * pedido de mudança usando o token do link.
 */
export const ConfirmForm: React.FC<ConfirmFormProps> = ({ token, onSuccess }) => {
  /** Password nova escrita. */
  const [password, setPassword] = useState("");
  /** Repetição da password nova. */
  const [confirmPassword, setConfirmPassword] = useState("");
  /** Primeiro campo mostrado em texto simples. */
  const [showPassword, setShowPassword] = useState(false);
  /** Segundo campo mostrado em texto simples. */
  const [showConfirm, setShowConfirm] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<{
    password?: string;
    confirm?: string;
  }>({});
  const [generalError, setGeneralError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const { t } = useTranslation();

  const validateField = (name: string, value: string): string | undefined => {
    if (name === "password") {
      if (!value) return t("passwordRequired");
      // Só o comprimento, que é a única regra que a lista por baixo do campo
      // mostra. O servidor corre mais quatro validadores que o browser não
      // tem (password comum, só de algarismos, parecida com os dados da conta
      // e com palavras do contexto), e por isso uma password aceite aqui pode
      // ainda ser recusada lá — a recusa chega como erro do campo.
      const ruleKey = passwordRuleErrorKey(value);
      if (ruleKey) return t(ruleKey);
    }
    if (name === "confirm") {
      if (!value) return t("confirmPasswordRequired");
      if (value !== password) return t("passwordsDoNotMatch");
    }
    return undefined;
  };

  const handleBlur = (name: string, value: string) => {
    setFieldErrors((prev) => ({ ...prev, [name]: validateField(name, value) }));
  };

  // A confirmação é reavaliada a cada tecla depois de ter sido escrita, para o
  // "não coincidem" desaparecer no momento em que passa a coincidir, em vez de
  // ficar no ecrã até ao blur seguinte.
  const handleConfirmChange = (value: string) => {
    setConfirmPassword(value);
    setFieldErrors((prev) => ({
      ...prev,
      confirm: prev.confirm !== undefined ? validateField("confirm", value) : prev.confirm,
    }));
  };

  const strength = passwordStrength(password);
  const confirmMatches = confirmPassword.length > 0 && confirmPassword === password;

  const handleFocus = (name: string) => {
    setFieldErrors((prev) => ({ ...prev, [name]: undefined }));
    setGeneralError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setGeneralError(null);

    const pwErr = validateField("password", password);
    const confirmErr = validateField("confirm", confirmPassword);
    setFieldErrors({ password: pwErr, confirm: confirmErr });
    if (pwErr || confirmErr) return;

    setIsLoading(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/auth/password-reset/confirm/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          token,
          password,
          confirm_password: confirmPassword,
        }),
      });
      if (!res.ok) {
        const body = await readApiError(res);
        const passwordKey = fieldErrorKey(body, "password") ?? fieldErrorKey(body, "confirm_password");
        setGeneralError(t(passwordKey ?? RESET_LINK_ERROR_KEYS[body.code ?? ""] ?? "invalidOrExpiredLink"));
        return;
      }
      onSuccess();
    } catch {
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
            <Lock size={48} />
          </div>
        </div>
        <h1 className="auth-title">
          {t("newPasswordTitle")}
        </h1>
        <p className="auth-microcopy">
          {t("newPasswordSubtitle")}
        </p>
      </header>

      <AuthErrorBox message={generalError} />

      <form onSubmit={handleSubmit} className="space-y-5" noValidate>
        {/* New password */}
        <div>
          <div className="relative group">
            <Lock
              className="auth-input-icon-left"
              size={20}
            />
            <input
              type={showPassword ? "text" : "password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onBlur={(e) => handleBlur("password", e.target.value)}
              onFocus={() => handleFocus("password")}
              placeholder={t("newPasswordPlaceholder")}
              autoComplete="new-password"
              aria-invalid={!!fieldErrors.password}
              aria-describedby={fieldErrors.password ? "reset-password-error new-password-rules" : "new-password-rules"}
              aria-label={t("newPasswordPlaceholder")}
              className={`w-full pl-14 pr-14 py-5 rounded-2xl border bg-white/5 text-white text-base outline-none transition-all focus:bg-white/10 placeholder:text-white/80 placeholder:italic shadow-inner ${
                fieldErrors.password
                  ? "border-red-500/60 focus:border-red-500"
                  : "border-white/40 focus:border-white/40"
              }`}
            />
            <button
              type="button"
              onClick={() => setShowPassword(!showPassword)}
              aria-label={t(showPassword ? "hidePassword" : "showPassword")}
              aria-pressed={showPassword}
              className="min-h-11 min-w-11 auth-input-icon-right"
            >
              {showPassword ? <EyeOff size={20} aria-hidden="true" /> : <Eye size={20} aria-hidden="true" />}
            </button>
          </div>
          {fieldErrors.password && (
            <p id="reset-password-error" className="auth-error-text">{fieldErrors.password}</p>
          )}
          {/* Regras a cumprir, que saem do ecrã quando estão cumpridas, e a
              barra de força — as mesmas do registo (lib/passwordRules.ts). */}
          <FieldRequirements
            rules={passwordRequirements(password)}
            show={password.length > 0}
            id="new-password-rules"
            note={t(PASSWORD_RULES_NOTE_KEY)}
          />
          {password && !fieldErrors.password && (
            <div className="mt-3 px-1">
              <div className="mb-1 flex gap-1">
                {[1, 2, 3, 4].map((i) => (
                  <div
                    key={i}
                    className={`h-1.5 flex-1 rounded-full transition-all duration-300 ${
                      strength.score >= i ? strength.color : "bg-white/10"
                    }`}
                  />
                ))}
              </div>
              {strength.labelKey && (
                <p className="label-eyebrow">
                  {t("pwStrengthLabel")}: {t(strength.labelKey)}
                </p>
              )}
            </div>
          )}
        </div>

        {/* Confirm password */}
        <div>
          <div className="relative group">
            <Lock
              className="auth-input-icon-left"
              size={20}
            />
            <input
              type={showConfirm ? "text" : "password"}
              value={confirmPassword}
              onChange={(e) => handleConfirmChange(e.target.value)}
              onBlur={(e) => handleBlur("confirm", e.target.value)}
              onFocus={() => handleFocus("confirm")}
              placeholder={t("confirmNewPasswordPlaceholder")}
              autoComplete="new-password"
              aria-invalid={!!fieldErrors.confirm}
              aria-describedby={fieldErrors.confirm ? "reset-confirm-error" : undefined}
              aria-label={t("confirmNewPasswordPlaceholder")}
              className={`w-full pl-14 pr-14 py-5 rounded-2xl border bg-white/5 text-white text-base outline-none transition-all focus:bg-white/10 placeholder:text-white/80 placeholder:italic shadow-inner ${
                fieldErrors.confirm
                  ? "border-red-500/60 focus:border-red-500"
                  : "border-white/40 focus:border-white/40"
              }`}
            />
            <button
              type="button"
              onClick={() => setShowConfirm(!showConfirm)}
              aria-label={t(showConfirm ? "hidePassword" : "showPassword")}
              aria-pressed={showConfirm}
              className="min-h-11 min-w-11 auth-input-icon-right"
            >
              {showConfirm ? <EyeOff size={20} aria-hidden="true" /> : <Eye size={20} aria-hidden="true" />}
            </button>
          </div>
          {fieldErrors.confirm && (
            <p id="reset-confirm-error" className="auth-error-text">{fieldErrors.confirm}</p>
          )}
          {!fieldErrors.confirm && confirmMatches && (
            <p className="mt-2 text-xs text-emerald-300">{t("passwordsMatch")}</p>
          )}
        </div>

        <button
          type="submit"
          disabled={isLoading}
          className="min-h-11 min-w-11 auth-btn-white transition-all active:scale-[0.97] hover:bg-indigo-50 shadow-xl disabled:opacity-50 mt-4"
        >
          {isLoading ? (
            <div className="flex items-center justify-center gap-3">
              <Loader2 size={18} className="animate-spin" />
              <span>{t("updating")}</span>
            </div>
          ) : (
            t("setNewPassword")
          )}
        </button>
      </form>
    </>
  );
};
