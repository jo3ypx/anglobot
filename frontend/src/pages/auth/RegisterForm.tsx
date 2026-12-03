// src/pages/auth/RegisterForm.tsx
//
// Formulário de registo da AuthHome: email, password e confirmação (com
// validação), hCaptcha, aceitação dos Termos e Condições (num modal) e botão de
// criar conta.

import { useState } from "react";
import { AtSign, Check, Lock, Eye, EyeOff, Loader2 } from "lucide-react";
import { useRegisterForm } from "../../hooks/auth/useRegisterForm";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { Modal } from "../../components/common/Modal";
import { FieldRequirements } from "../../components/common/FieldRequirements";
import { passwordRequirements, PASSWORD_RULES_NOTE_KEY } from "../../lib/passwordRules";
import { CaptchaField } from "./CaptchaField";
import { AuthErrorBox } from "../../components/auth/AuthErrorBox";

/**
 * Desenha os campos do registo. A validação e o pedido vivem em
 * `useRegisterForm`; aqui fica só o que se vê, incluindo o modal dos Termos e
 * Condições.
 */
export const RegisterForm: React.FC = () => {
  const { t, lang } = useTranslation();
  // O desafio do hCaptcha só é montado a partir daqui (pages/auth/CaptchaField.tsx).
  // Fica armado ao primeiro foco em qualquer campo do formulário: quem vai
  // submeter passa sempre por aí, e quem só abriu a página não paga o pedido
  // a hcaptcha.com.
  const [captchaArmed, setCaptchaArmed] = useState(false);

  const {
    email,
    password,
    confirmPassword,
    showPassword,
    showConfirm,
    hcaptchaToken,
    isLoading,
    generalError,
    fieldErrors,
    passwordStrength,
    setEmail,
    setPassword,
    setConfirmPassword,
    setShowPassword,
    setShowConfirm,
    setHcaptchaToken,
    handleBlur,
    handleFocus,
    handleSubmit,
    termsAccepted,
    setTermsAccepted,
    twoFactorRequested,
    setTwoFactorRequested,
  } = useRegisterForm();

  const [showTermsModal, setShowTermsModal] = useState(false);

  return (
    <>
      <header className="text-center mb-12">
        <h1 className="auth-title-sm">
          {t("registerTitle")}
        </h1>
        <p className="auth-note-text">
          {t("registerSubtitle")}
        </p>
      </header>

      <AuthErrorBox message={generalError} />

      <form
        onSubmit={handleSubmit}
        onFocusCapture={() => setCaptchaArmed(true)}
        className="space-y-5"
        noValidate
      >
        {/* Email */}
        <div>
          <div className="relative group">
            <AtSign
              className="auth-input-icon-left"
              size={20}
            />
            <input
              type="text"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              onBlur={(e) => handleBlur("email", e.target.value)}
              onFocus={() => handleFocus("email")}
              placeholder={t("emailAddressPlaceholder")}
              autoComplete="email"
              aria-invalid={!!fieldErrors.email}
              aria-describedby={fieldErrors.email ? "register-email-error" : undefined}
              aria-label={t("emailAddressPlaceholder")}
              className={`w-full pl-14 pr-6 py-5 rounded-2xl border bg-white/5 text-white text-base outline-none transition-all focus:bg-white/10 placeholder:text-white/80 placeholder:italic shadow-inner ${
                fieldErrors.email
                  ? "border-red-500/60 focus:border-red-500"
                  : "border-white/40 focus:border-white/40"
              }`}
            />
          </div>
          {fieldErrors.email && (
            <p id="register-email-error" className="auth-error-text">
              {fieldErrors.email}
            </p>
          )}
        </div>

        {/* Password */}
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
              placeholder={t("passwordPlaceholder")}
              autoComplete="new-password"
              aria-invalid={!!fieldErrors.password}
              aria-describedby={fieldErrors.password ? "register-password-error register-password-rules" : "register-password-rules"}
              aria-label={t("passwordPlaceholder")}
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
            <p id="register-password-error" className="auth-error-text">
              {fieldErrors.password}
            </p>
          )}
          {/* Regras a cumprir enquanto a password é escrita; saem quando
              estão cumpridas (components/common/FieldRequirements.tsx). A
              barra por baixo é a força, que é conselho e não regra. */}
          <FieldRequirements
            rules={passwordRequirements(password)}
            show={password.length > 0}
            id="register-password-rules"
            note={t(PASSWORD_RULES_NOTE_KEY)}
          />
          {password && !fieldErrors.password && (
            <div className="mt-3 px-1">
              <div className="flex gap-1 mb-1">
                {[1, 2, 3, 4].map((i) => (
                  <div
                    key={i}
                    className={`h-1.5 flex-1 rounded-full transition-all duration-300 ${
                      passwordStrength.score >= i
                        ? passwordStrength.color
                        : "bg-white/10"
                    }`}
                  />
                ))}
              </div>
              {passwordStrength.label && (
                <p className="label-eyebrow">
                  {passwordStrength.label}
                </p>
              )}
            </div>
          )}
        </div>

        {/* Confirm Password */}
        <div>
          <div className="relative group">
            <Lock
              className="auth-input-icon-left"
              size={20}
            />
            <input
              type={showConfirm ? "text" : "password"}
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              onBlur={(e) => handleBlur("confirm", e.target.value)}
              onFocus={() => handleFocus("confirm")}
              placeholder={t("confirmPasswordPlaceholder")}
              autoComplete="new-password"
              aria-invalid={!!fieldErrors.confirm}
              aria-describedby={fieldErrors.confirm ? "register-confirm-error" : undefined}
              aria-label={t("confirmPasswordPlaceholder")}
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
          {fieldErrors.confirm ? (
            <p id="register-confirm-error" className="auth-error-text">
              {fieldErrors.confirm}
            </p>
          ) : confirmPassword && password && confirmPassword === password ? (
            <p className="text-emerald-300 text-sm font-medium px-2 mt-2">
              {t("passwordsMatch")}
            </p>
          ) : null}
        </div>

        {/* hCaptcha — montado só depois de a pessoa mexer no formulário
            (pages/auth/CaptchaField.tsx). */}
        <CaptchaField lang={lang} armed={captchaArmed} onToken={setHcaptchaToken} />

        {/* Terms & Conditions */}
        <div className="flex items-start gap-3 px-1">
          {/* Área de toque de 44 px à volta de uma caixa de 20 px: as duas
              medidas estavam na mesma classe (min-h-11 com w-5), o mínimo
              ganhava e desenhava um quadrado de 44 px com um visto minúsculo
              lá dentro. */}
          <button
            type="button"
            role="checkbox"
            aria-checked={termsAccepted}
            aria-labelledby="register-terms-label"
            onClick={() => setTermsAccepted(!termsAccepted)}
            className="-m-3 flex min-h-11 min-w-11 shrink-0 items-center justify-center p-3"
          >
            <span
              className={`flex h-5 w-5 items-center justify-center rounded-md border-2 transition-all ${
                termsAccepted
                  ? "border-indigo-500 bg-indigo-600"
                  : "border-white/40 bg-transparent"
              }`}
            >
              {termsAccepted && <Check size={14} strokeWidth={3} className="text-white" />}
            </span>
          </button>
          <p id="register-terms-label" className="text-sm leading-relaxed text-white/80">
            {t("iAccept")}{" "}
            <button
              type="button"
              onClick={() => setShowTermsModal(true)}
              className="text-indigo-200 underline decoration-indigo-500/50 transition-colors hover:text-indigo-100"
            >
              {t("termsAndConditions")}
            </button>
          </p>
        </div>

        {/* Verificação em dois passos, opcional. Fica registada como intenção:
            no registo não há sessão nem email verificado, e o segredo TOTP não
            pode ser mostrado antes disso — a activação acontece no primeiro
            acesso, antes do onboarding. */}
        <div className="flex items-start gap-3 px-1">
          <button
            type="button"
            role="checkbox"
            aria-checked={twoFactorRequested}
            aria-labelledby="register-two-factor-label"
            onClick={() => setTwoFactorRequested(!twoFactorRequested)}
            className="-m-3 flex min-h-11 min-w-11 shrink-0 items-center justify-center p-3"
          >
            <span
              className={`flex h-5 w-5 items-center justify-center rounded-md border-2 transition-all ${
                twoFactorRequested
                  ? "border-indigo-500 bg-indigo-600"
                  : "border-white/40 bg-transparent"
              }`}
            >
              {twoFactorRequested && <Check size={14} strokeWidth={3} className="text-white" />}
            </span>
          </button>
          <p className="text-sm leading-relaxed text-white/80">
            <span id="register-two-factor-label">{t("registerEnableTwoFactor")}</span>
            <span className="mt-1 block text-xs text-white/80">
              {t("registerEnableTwoFactorHint")}
            </span>
          </p>
        </div>

        <button
          type="submit"
          disabled={isLoading || !hcaptchaToken || !termsAccepted}
          className="min-h-11 min-w-11 auth-btn-white transition-all active:scale-[0.97] hover:bg-indigo-50 shadow-xl shadow-white/5 disabled:opacity-50 mt-2"
        >
          {isLoading ? (
            <span className="flex items-center justify-center gap-2">
              <Loader2 size={16} className="animate-spin" />
              {t("creatingAccount")}
            </span>
          ) : (
            t("createAccount")
          )}
        </button>
      </form>

      {/* Terms & Conditions Modal. O botão de fechar é o do próprio Modal
          (`showCloseButton`), o mesmo dos modais do conteúdo de um step e do
          material de estudo: um modal com um X próprio ficava com um botão de
          outro feitio no mesmo canto. */}
      <Modal
        isOpen={showTermsModal}
        onClose={() => setShowTermsModal(false)}
        labelledBy="terms-modal-title"
        showCloseButton
      >
        <div className="flex flex-col gap-4">
          <h2
            id="terms-modal-title"
            className="section-title text-center px-12"
          >
            {t("termsAndConditions")}
          </h2>
          <div className="max-h-80 overflow-y-auto custom-scrollbar pr-4 text-white/80 text-sm leading-relaxed space-y-4">
            <p>{t("termsSection1")}</p>
            <p>{t("termsSection2")}</p>
            <p>{t("termsSection3")}</p>
            <p>{t("termsSection4")}</p>
          </div>
          <div className="flex gap-3 pt-2">
            <button
              onClick={() => {
                setTermsAccepted(true);
                setShowTermsModal(false);
              }}
              className="min-h-11 min-w-11 modal-btn-primary"
            >
              {t("acceptTerms")}
            </button>
            <button
              onClick={() => setShowTermsModal(false)}
              className="min-h-11 min-w-11 modal-btn-secondary"
            >
              {t("close")}
            </button>
          </div>
        </div>
      </Modal>
    </>
  );
};
