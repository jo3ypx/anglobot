// src/pages/auth/LoginFields.tsx
//
// Formulário de login da AuthHome: username ou email, password, link de
// recuperação, hCaptcha e botão de entrar. Erros de login aparecem num alerta.
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { AtSign, Lock, Eye, EyeOff } from "lucide-react";
import { CaptchaField } from "./CaptchaField";
import { useAuth } from "@/hooks/auth/useAuth";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { AlertModal } from "../../components/common/AlertModal";
import { AuthRequestError } from "../../lib/authRequestError";
import { apiErrorKey } from "../../lib/apiErrors";

/**
 * Junta a mensagem de erro e a linha neutra numa frase só, garantindo a
 * pontuação entre as duas. As mensagens de erro vêm de `apiErrors.ts` e não
 * fecham todas com ponto final: coladas por um espaço, davam uma frase corrida
 * ("…tenta novamente Se te acabaste de registar…").
 */
function joinSentences(first: string | null, second: string): string {
  const head = (first ?? "").trim();
  if (!head) return second;
  const punctuated = /[.!?]$/.test(head) ? head : `${head}.`;
  return `${punctuated} ${second}`;
}

/** Props do `LoginFields`. */
interface LoginFieldsProps {
  /** Pedido de abrir o modal de recuperação de password. */
  onForgotPassword: () => void;
  // Chamado com o two_factor_token assim que o login pede o 2º passo —
  // AuthHome.tsx é quem mostra o ecrã de código, não este componente
  // (mesmo padrão de responsabilidade que RegisterForm/AuthHome).
  onTwoFactorRequired: (token: string) => void;
  // Chamado com o access token assim que o login (sem 2FA) é bem
  // sucedido — AuthHome.tsx decide para onde navegar a seguir
  // (onboarding vs dashboard).
  onLoginSuccess: (accessToken: string) => void;
}

/**
 * Desenha os campos, valida-os e faz o pedido de login. O resultado sai por
 * `onTwoFactorRequired` ou `onLoginSuccess`; os erros ficam num alerta aqui.
 */
export const LoginFields: React.FC<LoginFieldsProps> = ({
  onForgotPassword,
  onTwoFactorRequired,
  onLoginSuccess,
}) => {
  /** Utilizador ou email escrito no primeiro campo. */
  const [identifier, setIdentifier] = useState("");
  /** Password escrita. */
  const [password, setPassword] = useState("");
  /** Password mostrada em texto simples. */
  const [showPassword, setShowPassword] = useState(false);
  /** Token do hCaptcha; sem ele o formulário não é submetido. */
  const [hcaptchaToken, setHcaptchaToken] = useState<string | null>(null);
  // O desafio do hCaptcha só é montado a partir daqui (pages/auth/CaptchaField.tsx).
  // Fica armado ao primeiro foco em qualquer campo do formulário: quem vai
  // submeter passa sempre por aí, e quem só abriu a página não paga o pedido
  // a hcaptcha.com.
  const [captchaArmed, setCaptchaArmed] = useState(false);

  /** Mensagem do alerta de login falhado; null esconde o alerta. */
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<{
    identifier?: string;
    password?: string;
  }>({});
  const [isLoading, setIsLoading] = useState(false);

  const { login, sessionExpired } = useAuth();
  const { t, lang } = useTranslation();
  const navigate = useNavigate();

  /** Erro de um campo obrigatório vazio, ou undefined se estiver preenchido. */
  const validateField = (name: string, value: string): string | undefined => {
    if (name === "identifier") {
      if (!value.trim()) return t("identifierRequired");
    }
    if (name === "password") {
      if (!value) return t("passwordRequired");
    }
    return undefined;
  };

  /** Valida o campo quando perde o foco. */
  const handleBlur = (name: string, value: string) => {
    setFieldErrors((prev) => ({ ...prev, [name]: validateField(name, value) }));
  };

  /** Limpa o erro do campo e o alerta quando o aluno volta a escrever. */
  const handleFocus = (name: string) => {
    setFieldErrors((prev) => ({ ...prev, [name]: undefined }));
    setError(null);
  };

  /**
   * Valida os campos e o hCaptcha e faz o pedido de login. Uma conta com
   * verificação em dois passos sai por `onTwoFactorRequired`; as restantes por
   * `onLoginSuccess`.
   */
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const identifierErr = validateField("identifier", identifier);
    const passwordErr = validateField("password", password);
    setFieldErrors({ identifier: identifierErr, password: passwordErr });
    if (identifierErr || passwordErr) return;

    if (!hcaptchaToken) {
      setError(t("completeCaptcha"));
      return;
    }

    setIsLoading(true);
    try {
      const result = await login(identifier.trim(), password, hcaptchaToken);

      if (result.status === "two_factor_required") {
        onTwoFactorRequired(result.twoFactorToken);
        return;
      }

      onLoginSuccess(result.accessToken);
    } catch (err) {
      setError(t(err instanceof AuthRequestError ? apiErrorKey(err.code, "invalidCredentials") : "networkError"));
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <>
      <header className="text-center mb-12">
        <h1 className="auth-title-sm">
          {t("welcomeBack")}
        </h1>
        <p className="auth-note-text">
          {t("welcomeBackSubtitle")}
        </p>
      </header>

      {sessionExpired && !error && (
        <div className="auth-warning-box">
          {t("sessionExpiredBanner")}
        </div>
      )}

      {/* Alerta de login falhado. A mensagem é a mesma para email errado,
          password errada e email por verificar — é assim que o servidor
          responde, para não revelar se a conta existe. A linha neutra e o
          botão de reenvio servem quem se registou e não confirmou o email,
          sem dizer nada sobre a conta. */}
      <AlertModal
        isOpen={!!error}
        onClose={() => setError(null)}
        title={t("loginFailedTitle")}
        body={joinSentences(error, t("loginFailedVerifyHint"))}
        labelledBy="login-failed-modal-title"
        variant="warning"
        secondaryCta={{
          label: t("resendVerification"),
          onClick: () => navigate("/register?resend=1", { replace: true }),
        }}
      />

      <form
        onSubmit={handleSubmit}
        onFocusCapture={() => setCaptchaArmed(true)}
        className="space-y-5"
        noValidate
      >
        {/* Identifier */}
        <div>
          <div className="relative group">
            <AtSign
              className="auth-input-icon-left"
              size={20}
            />
            <input
              type="text"
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              onBlur={(e) => handleBlur("identifier", e.target.value)}
              onFocus={() => handleFocus("identifier")}
              placeholder={t("usernamePlaceholder")}
              autoComplete="username"
              aria-invalid={!!fieldErrors.identifier}
              aria-describedby={fieldErrors.identifier ? "login-identifier-error" : undefined}
              aria-label={t("usernamePlaceholder")}
              className={`w-full pl-14 pr-6 py-5 rounded-2xl border bg-white/5 text-white text-base outline-none transition-all focus:bg-white/10 placeholder:text-white/80 placeholder:italic shadow-inner ${
                fieldErrors.identifier
                  ? "border-red-500/60 focus:border-red-500"
                  : "border-white/40 focus:border-white/40"
              }`}
            />
          </div>
          {fieldErrors.identifier && (
            <p id="login-identifier-error" className="auth-error-text">
              {fieldErrors.identifier}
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
              autoComplete="current-password"
              aria-invalid={!!fieldErrors.password}
              aria-describedby={fieldErrors.password ? "login-password-error" : undefined}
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
            <p id="login-password-error" className="auth-error-text">
              {fieldErrors.password}
            </p>
          )}
        </div>

        <div className="flex justify-end px-1">
          <button
            type="button"
            onClick={onForgotPassword}
            className="min-h-11 min-w-11 text-xs text-white/80 hover:text-white underline transition-all font-bold uppercase tracking-widest"
          >
            {t("forgotPassword")}
          </button>
        </div>

        {/* O desafio é montado só depois de a pessoa mexer no formulário, e
            vem num pedaço à parte (pages/auth/CaptchaField.tsx). */}
        <CaptchaField lang={lang} armed={captchaArmed} onToken={setHcaptchaToken} />

        <button
          type="submit"
          disabled={isLoading || !hcaptchaToken}
          className="min-h-11 min-w-11 auth-btn-white transition-all active:scale-95 hover:bg-indigo-50 shadow-xl shadow-white/5 disabled:opacity-50 mt-4"
        >
          {isLoading ? t("connecting") : t("loginButton")}
        </button>
      </form>
    </>
  );
};
