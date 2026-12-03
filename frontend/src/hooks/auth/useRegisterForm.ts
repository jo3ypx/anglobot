/**
 * src/hooks/auth/useRegisterForm.ts
 *
 * Lógica do formulário de registo: validação dos campos, força da password
 * e envio (POST /api/auth/register/), com navegação para o aviso de registo
 * concluído.
 */

import { useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { apiFetch } from "../../lib/api";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { apiErrorKey, fieldErrorKey, readApiError } from "../../lib/apiErrors";
import {
  passwordRuleErrorKey,
  passwordStrength as passwordScore,
} from "../../lib/passwordRules";

/* ─── TYPES ────────────────────────────────────────────────────────────────── */

/** A força da password, já traduzida para o ecrã. */
export interface PasswordStrength {
  /** Pontuação de 0 a 4, que dá o número de segmentos cheios da barra. */
  score: number;
  /** Nome da força na língua da interface; vazio com o campo vazio. */
  label: string;
  /** Classe da cor da barra (ex.: "bg-red-500"). */
  color: string;
}

/** Estado e acções que o formulário de registo usa. */
export interface UseRegisterFormReturn {
  /** Texto do campo do email. */
  email: string;
  /** Texto do campo da password. */
  password: string;
  /** Texto do campo de confirmação da password. */
  confirmPassword: string;
  /** true mostra a password em texto legível. */
  showPassword: boolean;
  /** true mostra a confirmação em texto legível. */
  showConfirm: boolean;
  /** Token do hCaptcha resolvido; null enquanto não o estiver. */
  hcaptchaToken: string | null;
  /** true com a caixa dos termos assinalada. */
  termsAccepted: boolean;
  /** Assinala ou desassinala os termos. */
  setTermsAccepted: (v: boolean) => void;
  /** Activar a verificação em dois passos; a activação é no primeiro acesso. */
  twoFactorRequested: boolean;
  /** Liga ou desliga o pedido de verificação em dois passos. */
  setTwoFactorRequested: (v: boolean) => void;
  /** true enquanto o pedido de registo está em curso. */
  isLoading: boolean;
  /** Mensagem de erro do formulário inteiro; null quando não há. */
  generalError: string | null;
  /** Mensagem de erro de cada campo; a chave falta quando o campo está bem. */
  fieldErrors: { email?: string; password?: string; confirm?: string };
  /** A força da password escrita, recalculada a cada render. */
  passwordStrength: PasswordStrength;
  /** Escreve no campo do email. */
  setEmail: (v: string) => void;
  /** Escreve no campo da password. */
  setPassword: (v: string) => void;
  /** Escreve no campo de confirmação. */
  setConfirmPassword: (v: string) => void;
  /** Mostra ou esconde a password. */
  setShowPassword: (v: boolean) => void;
  /** Mostra ou esconde a confirmação. */
  setShowConfirm: (v: boolean) => void;
  /** Guarda o token do hCaptcha, ou limpa-o quando ele expira. */
  setHcaptchaToken: (v: string | null) => void;
  /** Ao sair de um campo, valida-o e mostra o erro que ele tiver. */
  handleBlur: (name: string, value: string) => void;
  /** Ao entrar num campo, limpa o erro dele e o erro geral. */
  handleFocus: (name: string) => void;
  /** Valida tudo, envia o registo e, com sucesso, navega para o aviso de conta criada. */
  handleSubmit: (e: React.FormEvent) => Promise<void>;
}

/* ─── HOOK ─────────────────────────────────────────────────────────────────── */

/**
 * Guarda o estado dos campos, valida-os ao sair de cada um e no envio, e faz
 * o POST do registo. Um erro de campo devolvido pelo servidor aparece como
 * erro geral, pela ordem email, password, confirmação e termos.
 */
export function useRegisterForm(): UseRegisterFormReturn {
  const navigate = useNavigate();
  const { t } = useTranslation();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [hcaptchaToken, setHcaptchaToken] = useState<string | null>(null);
  const [termsAccepted, setTermsAccepted] = useState(false);
  const [twoFactorRequested, setTwoFactorRequested] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [generalError, setGeneralError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<{
    email?: string;
    password?: string;
    confirm?: string;
  }>({});

  /* ─── PASSWORD STRENGTH ──────────────────────────────────────────────── */
  // O cálculo está em lib/passwordRules.ts, partilhado com a nova password da
  // recuperação: as duas páginas têm de medir o mesmo.
  const { score, labelKey, color } = passwordScore(password);
  const passwordStrength: PasswordStrength = {
    score,
    label: labelKey ? t(labelKey) : "",
    color,
  };

  /* ─── VALIDATION ─────────────────────────────────────────────────────── */
  const validateField = useCallback(
    (name: string, value: string): string | undefined => {
      if (name === "email") {
        if (!value) return t("emailRequired");
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) return t("emailInvalid");
      }
      if (name === "password") {
        if (!value) return t("passwordRequired");
        // As três regras que a lista por baixo do campo mostra: oito
        // caracteres, não ser só algarismos, e não conter palavras do
        // contexto da aplicação (lib/passwordRules.ts). São as do servidor
        // que o browser consegue verificar; as outras duas de
        // AUTH_PASSWORD_VALIDATORS chegam como erro do pedido.
        const ruleKey = passwordRuleErrorKey(value);
        if (ruleKey) return t(ruleKey);
      }
      if (name === "confirm") {
        if (!value) return t("confirmPasswordRequired");
        if (value !== password) return t("passwordsDoNotMatch");
      }
      return undefined;
    },
    [password, t],
  );

  const handleBlur = useCallback(
    (name: string, value: string) => {
      setFieldErrors((prev) => ({
        ...prev,
        [name]: validateField(name, value),
      }));
    },
    [validateField],
  );

  const handleFocus = useCallback((name: string) => {
    setFieldErrors((prev) => ({ ...prev, [name]: undefined }));
    setGeneralError(null);
  }, []);

  /* ─── SUBMIT ─────────────────────────────────────────────────────────── */
  const handleSubmit = useCallback(
    async (e: React.FormEvent) => {
      e.preventDefault();
      setGeneralError(null);

      const emailErr = validateField("email", email);
      const pwErr = validateField("password", password);
      const confirmErr = validateField("confirm", confirmPassword);
      setFieldErrors({ email: emailErr, password: pwErr, confirm: confirmErr });
      if (emailErr || pwErr || confirmErr) return;

      if (!termsAccepted) {
        setGeneralError(t("mustAcceptTerms"));
        return;
      }

      if (!hcaptchaToken) {
        setGeneralError(t("completeCaptcha"));
        return;
      }

      setIsLoading(true);
      try {
        const response = await apiFetch("/api/auth/register/", {
          method: "POST",
          json: {
            email: email.trim().toLowerCase(),
            password,
            confirm_password: confirmPassword,
            hcaptcha_token: hcaptchaToken,
            terms_accepted: termsAccepted,
            two_factor_requested: twoFactorRequested,
          },
        });

        if (!response.ok) {
          // Erros de validação: o primeiro campo com erro conhecido; os
          // restantes códigos (CAPTCHA, limite de pedidos) têm chave própria.
          const body = await readApiError(response);
          const fieldKey = ["email", "password", "confirm_password", "terms_accepted"]
            .map((field) => fieldErrorKey(body, field))
            .find((key) => key !== null);
          setGeneralError(t(fieldKey ?? apiErrorKey(body.code, "registrationFailed")));
          return;
        }

        navigate("/register?registered=1");
      } catch {
        setGeneralError(t("networkError"));
      } finally {
        setIsLoading(false);
      }
    },
    [
      email,
      password,
      confirmPassword,
      hcaptchaToken,
      termsAccepted,
      twoFactorRequested,
      validateField,
      navigate,
      t,
    ],
  );

  return {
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
    termsAccepted,
    setTermsAccepted,
    twoFactorRequested,
    setTwoFactorRequested,
    handleBlur,
    handleFocus,
    handleSubmit,
  };
}
