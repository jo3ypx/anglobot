/**
 * src/hooks/dashboard/profile/settings/useTwoFactor.ts
 *
 * Secção "Autenticação em dois passos" das definições do perfil.
 * Activação: `POST /api/auth/2fa/setup/` devolve o QR code e o segredo,
 * `POST /api/auth/2fa/enable/` confirma o código e devolve os códigos de
 * recuperação, mostrados uma única vez e **nunca guardados** — nem em
 * sessionStorage: com eles no ecrã, sair da página pede confirmação ao browser
 * e há um botão para os copiar de uma vez. Desactivação:
 * `POST /api/auth/2fa/disable/` com a password actual. Lote novo de códigos:
 * `POST /api/auth/2fa/regenerate-backup-codes/`, também com a password actual,
 * que mostra o lote no mesmo ecrã da activação e inutiliza o anterior.
 */
import { useState, useCallback, useEffect } from "react";
import { useAuthFetch } from "../../../auth/useAuthFetch";
import { translate } from "../../../../i18n/translate";
import { apiErrorKey, readApiError } from "../../../../lib/apiErrors";

/** Número de dígitos de um código da aplicação autenticadora. */
export const TWO_FACTOR_CODE_LENGTH = 6;

/** Um código completo: seis dígitos e mais nada. */
const TWO_FACTOR_CODE_PATTERN = /^\d{6}$/;

/**
 * true quando o código está completo e pode ser enviado.
 *
 * @param code O que está escrito no campo.
 */
export function isTwoFactorCodeComplete(code: string): boolean {
  return TWO_FACTOR_CODE_PATTERN.test(code.trim());
}

/**
 * Passo da activação: "idle" (sem activação a decorrer), "setup" (QR code e
 * campo do código) ou "backup_codes" (códigos de recuperação no ecrã).
 */
export type TwoFactorSetupStep = "idle" | "setup" | "backup_codes";

/** O estado das duas metades da secção: activar e desactivar. */
export interface UseTwoFactorReturn {
  // ── Activação ──────────────────────────────────────────────────────────
  /** Em que passo da activação a secção está. */
  setupStep: TwoFactorSetupStep;
  /** Imagem do QR code a ler na app autenticadora; null fora do passo "setup". */
  qrCode: string | null;
  /** O mesmo segredo em texto, para quem não consegue ler o QR code. */
  manualSecret: string | null;
  /** O código de seis dígitos escrito pelo utilizador. */
  setupCode: string;
  /** Escreve o código de seis dígitos. */
  setSetupCode: (v: string) => void;
  /** Erro da activação, já traduzido; null sem erro. */
  setupError: string | null;
  /** true enquanto se pede o QR code. */
  isStartingSetup: boolean;
  /** true enquanto se confirma o código. */
  isConfirmingSetup: boolean;
  /** Códigos de recuperação em claro, só em memória; null fora do passo deles. */
  backupCodes: string[] | null;
  /** Copia os códigos para a área de transferência; false se o browser recusar. */
  copyBackupCodes: () => Promise<boolean>;
  /** Pede o QR code e passa ao passo "setup". */
  handleStartSetup: () => Promise<void>;
  /** Desiste da activação e volta ao passo "idle". */
  handleCancelSetup: () => void;
  /** Confirma o código e recebe os códigos de recuperação. */
  handleConfirmSetup: () => Promise<void>;
  /** O utilizador diz que guardou os códigos: tira-os do ecrã e avisa o `onEnabled`. */
  handleFinishBackupCodes: () => void;
  // ── Desactivação ───────────────────────────────────────────────────────
  /** true com o campo da password da desactivação à vista. */
  showDisableForm: boolean;
  /** Abre e fecha o campo da password da desactivação. */
  setShowDisableForm: (v: boolean) => void;
  /** A password escrita para confirmar a desactivação. */
  disablePassword: string;
  /** Escreve a password da desactivação. */
  setDisablePassword: (v: string) => void;
  /** Erro da desactivação, já traduzido; null sem erro. */
  disableError: string | null;
  /** true enquanto o pedido de desactivação está a decorrer. */
  isDisabling: boolean;
  /** Desactiva a autenticação em dois passos com a password dada. */
  handleDisable: () => Promise<void>;
  // ── Gerar códigos de recuperação novos ─────────────────────────────────
  /** true com o campo da password da geração de códigos à vista. */
  showRegenerateForm: boolean;
  /** Abre e fecha o campo da password da geração de códigos. */
  setShowRegenerateForm: (v: boolean) => void;
  /** A password escrita para confirmar a geração de códigos. */
  regeneratePassword: string;
  /** Escreve a password da geração de códigos. */
  setRegeneratePassword: (v: string) => void;
  /** Erro da geração de códigos, já traduzido; null sem erro. */
  regenerateError: string | null;
  /** true enquanto o pedido de geração de códigos está a decorrer. */
  isRegenerating: boolean;
  /** Gera um lote novo de códigos de recuperação e mostra-o no ecrã. */
  handleRegenerateBackupCodes: () => Promise<void>;
}

/**
 * Reúne a activação e a desactivação da autenticação em dois passos.
 *
 * @param onEnabled chamado depois de o utilizador confirmar que guardou os códigos de recuperação.
 * @param onDisabled chamado depois de desactivar.
 */
export function useTwoFactor(onEnabled: () => void, onDisabled: () => void): UseTwoFactorReturn {
  const authFetch = useAuthFetch();

  /* ─── ACTIVAÇÃO ──────────────────────────────────────────────────────────── */
  const [setupStep, setSetupStep] = useState<TwoFactorSetupStep>("idle");
  const [qrCode, setQrCode] = useState<string | null>(null);
  const [manualSecret, setManualSecret] = useState<string | null>(null);
  const [setupCode, setSetupCode] = useState("");
  const [setupError, setSetupError] = useState<string | null>(null);
  const [isStartingSetup, setIsStartingSetup] = useState(false);
  const [isConfirmingSetup, setIsConfirmingSetup] = useState(false);
  // Códigos de recuperação em claro, só em memória. Não são guardados em
  // sessionStorage nem em lado nenhum: são segredos de longa duração (cada um
  // vale um login sem a app autenticadora) e o servidor só guarda o hash.
  // Contra o refresh acidental, o caminho é avisar antes de a página sair
  // (`beforeunload`, abaixo) e facilitar a cópia, não guardar o segredo.
  const [backupCodes, setBackupCodes] = useState<string[] | null>(null);

  const handleStartSetup = useCallback(async () => {
    setIsStartingSetup(true);
    setSetupError(null);
    try {
      const res = await authFetch("/api/auth/2fa/setup/", { method: "POST" });
      if (!res.ok) {
        const body = await readApiError(res);
        setSetupError(translate(apiErrorKey(body.code, "twoFactorSetupStartFailed")));
        return;
      }
      const data = await res.json();
      setQrCode(data.qr_code);
      setManualSecret(data.secret);
      setSetupStep("setup");
    } catch {
      setSetupError(translate("twoFactorSetupStartFailed"));
    } finally {
      setIsStartingSetup(false);
    }
  }, [authFetch]);

  const handleCancelSetup = useCallback(() => {
    setSetupStep("idle");
    setQrCode(null);
    setManualSecret(null);
    setSetupCode("");
    setSetupError(null);
  }, []);

  const handleConfirmSetup = useCallback(async () => {
    if (!setupCode.trim() || isConfirmingSetup) return;
    setIsConfirmingSetup(true);
    setSetupError(null);
    try {
      const res = await authFetch("/api/auth/2fa/enable/", {
        method: "POST",
        json: { code: setupCode.trim() },
      });
      if (!res.ok) {
        const body = await readApiError(res);
        setSetupError(translate(apiErrorKey(body.code, "twoFactorEnableFailed")));
        return;
      }
      const data = await res.json();
      setBackupCodes(data.backup_codes);
      setSetupStep("backup_codes");
    } catch {
      setSetupError(translate("twoFactorEnableFailed"));
    } finally {
      setIsConfirmingSetup(false);
    }
  }, [setupCode, isConfirmingSetup, authFetch]);

  const handleFinishBackupCodes = useCallback(() => {
    // Os códigos deixam de estar disponíveis: o backend só guarda o hash.
    setSetupStep("idle");
    setQrCode(null);
    setManualSecret(null);
    setSetupCode("");
    setBackupCodes(null);
    onEnabled();
  }, [onEnabled]);

  // Com os códigos no ecrã, sair ou recarregar a página perde-os para sempre
  // (o servidor só tem o hash): o browser pede confirmação. Não impede o
  // refresh — nada impede —, mas deixa de ser silencioso.
  useEffect(() => {
    if (setupStep !== "backup_codes") return;
    const warn = (event: BeforeUnloadEvent) => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [setupStep]);

  /** Copia os códigos para a área de transferência, um por linha. */
  const copyBackupCodes = useCallback(async (): Promise<boolean> => {
    if (!backupCodes) return false;
    try {
      await navigator.clipboard.writeText(backupCodes.join("\n"));
      return true;
    } catch {
      return false;
    }
  }, [backupCodes]);

  /* ─── DESACTIVAÇÃO ───────────────────────────────────────────────────────── */
  const [showDisableForm, setShowDisableForm] = useState(false);
  const [disablePassword, setDisablePassword] = useState("");
  const [disableError, setDisableError] = useState<string | null>(null);
  const [isDisabling, setIsDisabling] = useState(false);

  const handleDisable = useCallback(async () => {
    if (!disablePassword.trim() || isDisabling) return;
    setIsDisabling(true);
    setDisableError(null);
    try {
      const res = await authFetch("/api/auth/2fa/disable/", {
        method: "POST",
        json: { password: disablePassword },
      });
      if (!res.ok) {
        const body = await readApiError(res);
        setDisableError(translate(apiErrorKey(body.code, "twoFactorDisableFailed")));
        return;
      }
      setShowDisableForm(false);
      setDisablePassword("");
      onDisabled();
    } catch {
      setDisableError(translate("twoFactorDisableFailed"));
    } finally {
      setIsDisabling(false);
    }
  }, [disablePassword, isDisabling, onDisabled, authFetch]);

  /* ─── GERAR CÓDIGOS DE RECUPERAÇÃO NOVOS ─────────────────────────────────── */
  const [showRegenerateForm, setShowRegenerateForm] = useState(false);
  const [regeneratePassword, setRegeneratePassword] = useState("");
  const [regenerateError, setRegenerateError] = useState<string | null>(null);
  const [isRegenerating, setIsRegenerating] = useState(false);

  // O lote novo entra pelo mesmo passo "backup_codes" da activação: mesmo
  // ecrã, mesmo aviso de saída, mesmo botão de copiar. Os códigos anteriores
  // deixam de servir assim que o servidor responde.
  const handleRegenerateBackupCodes = useCallback(async () => {
    if (!regeneratePassword.trim() || isRegenerating) return;
    setIsRegenerating(true);
    setRegenerateError(null);
    try {
      const res = await authFetch("/api/auth/2fa/regenerate-backup-codes/", {
        method: "POST",
        json: { password: regeneratePassword },
      });
      if (!res.ok) {
        const body = await readApiError(res);
        setRegenerateError(translate(apiErrorKey(body.code, "twoFactorRegenerateFailed")));
        return;
      }
      const data = await res.json();
      setShowRegenerateForm(false);
      setRegeneratePassword("");
      setBackupCodes(data.backup_codes);
      setSetupStep("backup_codes");
    } catch {
      setRegenerateError(translate("twoFactorRegenerateFailed"));
    } finally {
      setIsRegenerating(false);
    }
  }, [regeneratePassword, isRegenerating, authFetch]);

  return {
    setupStep,
    qrCode,
    manualSecret,
    setupCode,
    setSetupCode,
    setupError,
    isStartingSetup,
    isConfirmingSetup,
    backupCodes,
    copyBackupCodes,
    handleStartSetup,
    handleCancelSetup,
    handleConfirmSetup,
    handleFinishBackupCodes,
    showDisableForm,
    setShowDisableForm,
    disablePassword,
    setDisablePassword,
    disableError,
    isDisabling,
    handleDisable,
    showRegenerateForm,
    setShowRegenerateForm,
    regeneratePassword,
    setRegeneratePassword,
    regenerateError,
    isRegenerating,
    handleRegenerateBackupCodes,
  };
}
