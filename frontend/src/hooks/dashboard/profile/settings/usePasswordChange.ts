/**
 * src/hooks/dashboard/profile/settings/usePasswordChange.ts
 *
 * Secção "Mudar password" das definições do perfil
 * (`POST /api/auth/change-password/`).
 */
import { useState, useCallback } from "react";
import { useAuthFetch } from "../../../auth/useAuthFetch";
import { useTranslation } from "../../../i18n/useTranslation";
import { apiErrorKey, fieldErrorKey, readApiError } from "../../../../lib/apiErrors";
import { passwordRuleErrorKey } from "../../../../lib/passwordRules";
import { passwordMeetsRules } from "../../../../lib/passwordRules";

/** Erros de validação por campo, com os nomes de campo do backend. */
export interface PasswordFieldErrors {
  /** Mensagem por baixo do campo da password actual. */
  current_password?: string;
  /** Mensagem por baixo do campo da password nova. */
  password?: string;
  /** Mensagem por baixo do campo de confirmação. */
  confirm_password?: string;
}

/** Os três campos da secção, o que os valida e o que os envia. */
export interface UsePasswordChangeReturn {
  /** O que está escrito no campo da password actual. */
  currentPassword: string;
  /** O que está escrito no campo da password nova. */
  newPassword: string;
  /** O que está escrito no campo de confirmação. */
  confirmNewPassword: string;
  /** true com a password actual à vista em vez de pontos. */
  showCurrentPassword: boolean;
  /** true com a password nova à vista em vez de pontos. */
  showNewPassword: boolean;
  /** true com a confirmação à vista em vez de pontos. */
  showConfirmPassword: boolean;
  /** Mensagens de erro por campo, já traduzidas; vazio sem erros. */
  passwordFieldErrors: PasswordFieldErrors;
  /** Erro que não pertence a nenhum campo (mensagem do backend ou de rede). */
  passwordGeneralError: string | null;
  /** true enquanto o pedido de mudança está a decorrer. */
  isChangingPassword: boolean;
  /** true depois de mudar a password; a secção passa a mostrar o botão para sair. */
  passwordChangeSuccess: boolean;
  /** true quando os três campos cumprem as regras e o botão pode ser carregado. */
  canChangePassword: boolean;
  /** Escreve o campo da password actual. */
  setCurrentPassword: (v: string) => void;
  /** Escreve o campo da password nova. */
  setNewPassword: (v: string) => void;
  /** Escreve o campo de confirmação. */
  setConfirmNewPassword: (v: string) => void;
  /** Mostra ou esconde a password actual. */
  setShowCurrentPassword: (v: boolean) => void;
  /** Mostra ou esconde a password nova. */
  setShowNewPassword: (v: boolean) => void;
  /** Mostra ou esconde a confirmação. */
  setShowConfirmPassword: (v: boolean) => void;
  /** Valida os campos e pede a mudança da password. */
  handleChangePassword: () => Promise<void>;
  /** Esvazia os três campos e limpa os erros e o estado de sucesso. */
  discardPasswordChanges: () => void;
}

/** Reúne o estado, a validação e o envio da secção de mudança de password. */
export function usePasswordChange(): UsePasswordChangeReturn {
  const authFetch = useAuthFetch();

  const { t } = useTranslation();

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmNewPassword, setConfirmNewPassword] = useState("");
  const [showCurrentPassword, setShowCurrentPassword] = useState(false);
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [passwordFieldErrors, setPasswordFieldErrors] = useState<PasswordFieldErrors>({});
  const [passwordGeneralError, setPasswordGeneralError] = useState<
    string | null
  >(null);
  const [isChangingPassword, setIsChangingPassword] = useState(false);
  const [passwordChangeSuccess, setPasswordChangeSuccess] = useState(false);

  // O botão só fica activo com a password actual preenchida, a nova com todos
  // os requisitos da lista cumpridos (os do registo, lib/passwordRules.ts) e a
  // confirmação igual à nova.
  const canChangePassword =
    currentPassword.length > 0 &&
    passwordMeetsRules(newPassword) &&
    newPassword === confirmNewPassword;

  /**
   * Valida os três campos e pede a mudança da password. Os erros do backend
   * são mostrados no campo correspondente ou numa mensagem geral. Com
   * sucesso, limpa os campos e mostra a mensagem de sucesso com o botão para
   * sair (a sessão deixa de ser válida).
   */
  const handleChangePassword = useCallback(async () => {
    setPasswordGeneralError(null);
    setPasswordFieldErrors({});

    if (!currentPassword) {
      setPasswordFieldErrors((prev) => ({
        ...prev,
        current_password: t("currentPasswordRequired"),
      }));
      return;
    }
    // As mesmas regras que o FieldRequirements mostra por baixo do campo
    // (lib/passwordRules.ts), como no registo e na reposição da password: o
    // que bloqueia o envio é exactamente o que está escrito no ecrã.
    const ruleKey = passwordRuleErrorKey(newPassword);
    if (ruleKey) {
      setPasswordFieldErrors((prev) => ({ ...prev, password: t(ruleKey) }));
      return;
    }
    if (newPassword !== confirmNewPassword) {
      setPasswordFieldErrors((prev) => ({
        ...prev,
        confirm_password: t("passwordsDoNotMatch"),
      }));
      return;
    }

    setIsChangingPassword(true);
    try {
      const res = await authFetch("/api/auth/change-password/", {
        method: "POST",
        json: {
          current_password: currentPassword,
          password: newPassword,
          confirm_password: confirmNewPassword,
        },
      });

      if (!res.ok) {
        const body = await readApiError(res);
        const fieldErrors: PasswordFieldErrors = {};
        if (body.code === "incorrect_password") {
          fieldErrors.current_password = t("currentPasswordIncorrect");
        }
        for (const field of ["current_password", "password", "confirm_password"] as const) {
          const key = fieldErrorKey(body, field);
          if (key) fieldErrors[field] = t(key);
        }
        if (Object.keys(fieldErrors).length > 0) {
          setPasswordFieldErrors(fieldErrors);
        } else {
          setPasswordGeneralError(t(apiErrorKey(body.code, "passwordChangeFailed")));
        }
        return;
      }

      setPasswordChangeSuccess(true);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmNewPassword("");
    } catch {
      setPasswordGeneralError(t("networkError"));
    } finally {
      setIsChangingPassword(false);
    }
  }, [currentPassword, newPassword, confirmNewPassword, t, authFetch]);

  /**
   * Esvazia os campos. Chamado ao fechar o modal: uma password escrita e não
   * submetida não fica na memória do formulário à espera da abertura seguinte.
   */
  const discardPasswordChanges = useCallback(() => {
    setCurrentPassword("");
    setNewPassword("");
    setConfirmNewPassword("");
    setShowCurrentPassword(false);
    setShowNewPassword(false);
    setShowConfirmPassword(false);
    setPasswordFieldErrors({});
    setPasswordGeneralError(null);
    setPasswordChangeSuccess(false);
  }, []);

  return {
    currentPassword,
    newPassword,
    confirmNewPassword,
    showCurrentPassword,
    showNewPassword,
    showConfirmPassword,
    passwordFieldErrors,
    passwordGeneralError,
    isChangingPassword,
    passwordChangeSuccess,
    canChangePassword,
    setCurrentPassword,
    setNewPassword,
    setConfirmNewPassword,
    setShowCurrentPassword,
    setShowNewPassword,
    setShowConfirmPassword,
    handleChangePassword,
    discardPasswordChanges,
  };
}
