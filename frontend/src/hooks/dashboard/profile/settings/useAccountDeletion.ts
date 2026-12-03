/**
 * src/hooks/dashboard/profile/settings/useAccountDeletion.ts
 *
 * Secção "Apagar conta" das definições do perfil
 * (`POST /api/auth/delete-account/`). Exige a password actual e escrever
 * "DELETE".
 *
 * Apagada a conta, a sessão não pode continuar aberta: o aviso fica no ecrã
 * durante LOGOUT_DELAY e o `logout` do contexto de autenticação corre sozinho,
 * pelo mesmo caminho do logout normal (limpa o estado, invalida o refresh
 * token e recarrega em /login). O aluno não tem nada para carregar.
 */
import { useState, useCallback, useEffect, useRef } from "react";
import { useAuth } from "../../../auth/useAuth";
import { useAuthFetch } from "../../../auth/useAuthFetch";
import { useTranslation } from "../../../i18n/useTranslation";
import { apiErrorKey, readApiError } from "../../../../lib/apiErrors";

/** Texto que o utilizador tem de escrever para confirmar. */
const DELETE_CONFIRMATION_TEXT = "DELETE";

/** Tempo, em ms, que o aviso fica no ecrã antes de a sessão ser terminada. */
const LOGOUT_DELAY = 3000;

/** Os dois campos de confirmação e o que apaga a conta. */
export interface UseAccountDeletionReturn {
  /** A password escrita para confirmar. */
  deletePassword: string;
  /** true com a password à vista em vez de pontos. */
  showDeletePassword: boolean;
  /** O texto de confirmação escrito pelo utilizador. */
  deleteConfirmText: string;
  /** true enquanto o pedido está a decorrer. */
  isDeletingAccount: boolean;
  /** Erro do pedido, já traduzido; null sem erro. */
  deleteAccountError: string | null;
  /** true depois de apagar a conta; a secção passa a mostrar o aviso de saída. */
  accountDeleted: boolean;
  /** true com a password preenchida e "DELETE" escrito exactamente assim. */
  canDeleteAccount: boolean;
  /** Escreve o campo da password. */
  setDeletePassword: (v: string) => void;
  /** Mostra ou esconde a password. */
  setShowDeletePassword: (v: boolean) => void;
  /** Escreve o campo do texto de confirmação. */
  setDeleteConfirmText: (v: string) => void;
  /** Pede o apagamento da conta. */
  handleDeleteAccount: () => Promise<void>;
}

/** Reúne o estado, a confirmação e o pedido do apagamento da conta. */
export function useAccountDeletion(): UseAccountDeletionReturn {
  const authFetch = useAuthFetch();
  const { logout } = useAuth();

  const { t } = useTranslation();

  const [deletePassword, setDeletePassword] = useState("");
  const [showDeletePassword, setShowDeletePassword] = useState(false);
  const [deleteConfirmText, setDeleteConfirmText] = useState("");
  const [isDeletingAccount, setIsDeletingAccount] = useState(false);
  const [deleteAccountError, setDeleteAccountError] = useState<string | null>(
    null,
  );
  const [accountDeleted, setAccountDeleted] = useState(false);
  /** Temporizador do logout automático, para o parar se o ecrã sair antes. */
  const logoutTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => () => {
    if (logoutTimerRef.current) clearTimeout(logoutTimerRef.current);
  }, []);

  const canDeleteAccount =
    deleteConfirmText === DELETE_CONFIRMATION_TEXT && deletePassword.length > 0;

  /**
   * Pede o apagamento da conta. Com sucesso, mostra o aviso e termina a sessão
   * ao fim de LOGOUT_DELAY. Em caso de erro, mostra a password errada ou a
   * mensagem genérica.
   */
  const handleDeleteAccount = useCallback(async () => {
    setDeleteAccountError(null);
    setIsDeletingAccount(true);
    try {
      const res = await authFetch("/api/auth/delete-account/", {
        method: "POST",
        json: { password: deletePassword },
      });
      if (!res.ok) {
        const body = await readApiError(res);
        setDeleteAccountError(t(apiErrorKey(body.code, "accountDeletionFailed")));
        return;
      }

      setAccountDeleted(true);
      logoutTimerRef.current = setTimeout(() => {
        void logout();
      }, LOGOUT_DELAY);
    } catch {
      setDeleteAccountError(t("networkError"));
    } finally {
      setIsDeletingAccount(false);
    }
  }, [deletePassword, t, authFetch, logout]);

  return {
    deletePassword,
    showDeletePassword,
    deleteConfirmText,
    isDeletingAccount,
    deleteAccountError,
    accountDeleted,
    canDeleteAccount,
    setDeletePassword,
    setShowDeletePassword,
    setDeleteConfirmText,
    handleDeleteAccount,
  };
}
