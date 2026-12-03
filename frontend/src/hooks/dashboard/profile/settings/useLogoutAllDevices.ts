/**
 * src/hooks/dashboard/profile/settings/useLogoutAllDevices.ts
 *
 * Secção "Terminar sessão em todos os dispositivos" das definições do
 * perfil (`POST /api/auth/logout-all-devices/`). O backend invalida também
 * a sessão actual, por isso, com sucesso, a página segue para o login.
 */
import { useState, useCallback } from "react";
import { useAuthFetch } from "../../../auth/useAuthFetch";
import { markIntentionalLogout } from "../../../../lib/intentionalLogout";
import { translate } from "../../../../i18n/translate";

/** O que o hook devolve à secção das definições. */
export interface UseLogoutAllDevicesReturn {
  /** true com o pedido de confirmação no ecrã. */
  showLogoutAllConfirm: boolean;
  /** Mostra ou esconde o pedido de confirmação. */
  setShowLogoutAllConfirm: (v: boolean) => void;
  /** O pedido está a decorrer. */
  isLoggingOutAll: boolean;
  /** Mensagem de erro traduzida; null quando não houve erro. */
  logoutAllError: string | null;
  /** Corta todas as sessões da conta. */
  handleLogoutAllDevices: () => Promise<void>;
}

/**
 * Com o pedido aceite, marca a saída como intencional — para o browser não
 * pedir confirmação ao sair — e substitui a página pelo login, sem a deixar
 * no histórico. Uma resposta com erro e uma falha de rede dão a mesma
 * mensagem, e o ecrã fica onde está.
 */
export function useLogoutAllDevices(): UseLogoutAllDevicesReturn {
  const authFetch = useAuthFetch();

  const [showLogoutAllConfirm, setShowLogoutAllConfirm] = useState(false);
  const [isLoggingOutAll, setIsLoggingOutAll] = useState(false);
  const [logoutAllError, setLogoutAllError] = useState<string | null>(null);

  const handleLogoutAllDevices = useCallback(async () => {
    setIsLoggingOutAll(true);
    setLogoutAllError(null);
    try {
      const res = await authFetch("/api/auth/logout-all-devices/", {
        method: "POST",
      });
      if (!res.ok) throw new Error();
      // markIntentionalLogout() evita o aviso de saída do browser; replace()
      // não deixa a página actual no histórico.
      markIntentionalLogout();
      window.location.replace("/login");
    } catch {
      setLogoutAllError(translate("logoutAllDevicesFailed"));
    } finally {
      setIsLoggingOutAll(false);
    }
  }, [authFetch]);

  return {
    showLogoutAllConfirm,
    setShowLogoutAllConfirm,
    isLoggingOutAll,
    logoutAllError,
    handleLogoutAllDevices,
  };
}
