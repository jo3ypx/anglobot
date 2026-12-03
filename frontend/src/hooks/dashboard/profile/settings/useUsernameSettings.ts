/**
 * src/hooks/dashboard/profile/settings/useUsernameSettings.ts
 *
 * Secção "Nome de utilizador" das definições do perfil: edição, verificação de
 * disponibilidade e gravação em `PATCH /api/auth/me/`.
 *
 * As regras são as mesmas do passo de onboarding (hooks/onboarding/
 * useAvatarNameForm.ts) e as do servidor (serializers/account/auth.py):
 * 3 a 30 caracteres, apenas letras, algarismos, "_", "." e "-", e o nome tem
 * de estar livre. A disponibilidade vem de `GET /api/auth/check-username/`,
 * meio segundo depois da última tecla.
 *
 * A verificação do browser é conveniência, não autoridade: o servidor recusa
 * com 400 e `extra.field_codes.username` (`username_taken`,
 * `username_invalid_chars`), e é essa resposta que decide.
 */
import { useState, useEffect, useRef, useCallback, type Dispatch, type SetStateAction } from "react";
import { useAuthFetch } from "../../../auth/useAuthFetch";
import { useTranslation } from "../../../i18n/useTranslation";
import { notifyProfileUpdated } from "../../shared/useProfileSync";
import type { UserProfile } from "../profileTypes";

/** Em que ponto está a verificação do nome de utilizador escrito. */
export type UsernameCheckStatus = "idle" | "checking" | "available" | "taken" | "invalid";

/** O campo do nome de utilizador, a sua verificação e a gravação. */
export interface UseUsernameSettingsReturn {
  /** O que está escrito no campo. */
  editUsername: string;
  /** Altera o campo e agenda a verificação de disponibilidade. */
  setEditUsername: (v: string) => void;
  /** Em que ponto está a verificação. */
  usernameStatus: UsernameCheckStatus;
  /** Motivo de o nome não servir, já traduzido; vazio quando não há. */
  usernameError: string;
  /** true enquanto a gravação está a decorrer. */
  isSavingUsername: boolean;
  /** true depois de gravar; abre o alerta de sucesso até ser fechado. */
  usernameSaved: boolean;
  /** Escreve o estado de gravado, usado para fechar o alerta. */
  setUsernameSaved: Dispatch<SetStateAction<boolean>>;
  /** true com o campo diferente do perfil e o nome verificado como livre. */
  canSaveUsername: boolean;
  /** Grava o nome de utilizador. */
  handleSaveUsername: () => Promise<void>;
  /** Repõe o campo pelo valor do perfil e limpa os avisos. */
  discardUsernameChanges: () => void;
}

/** Comprimento mínimo e máximo, iguais aos do servidor. */
const USERNAME_MIN = 3;
const USERNAME_MAX = 30;

/** Caracteres aceites, iguais aos do servidor. */
const USERNAME_PATTERN = /^[a-zA-Z0-9_.-]+$/;

/**
 * Espera, em ms, entre a última tecla e o pedido de disponibilidade. A pausa
 * curta de quem escreve devolvia resposta a meio da palavra, e o campo saltava
 * entre «a verificar», «livre» e «ocupado» a cada sílaba. O mesmo valor do
 * formulário do onboarding (hooks/onboarding/useAvatarNameForm.ts), que faz a
 * mesma verificação, e do erro por campo das definições do nome
 * (useNameSettings.ts).
 */
const CHECK_DELAY = 800;

/**
 * Reúne a edição, a verificação e a gravação do nome de utilizador.
 *
 * @param profile O perfil, de onde vem o valor inicial do campo.
 * @param setProfile Escreve o perfil, para a gravação o actualizar.
 */
export function useUsernameSettings(
  profile: UserProfile | null,
  setProfile: Dispatch<SetStateAction<UserProfile | null>>,
): UseUsernameSettingsReturn {
  const authFetch = useAuthFetch();
  const { t } = useTranslation();

  const [editUsername, setEditUsername] = useState(profile?.username ?? "");
  const [usernameStatus, setUsernameStatus] = useState<UsernameCheckStatus>("idle");
  const [usernameError, setUsernameError] = useState("");
  const [isSavingUsername, setIsSavingUsername] = useState(false);
  const [usernameSaved, setUsernameSaved] = useState(false);
  const profileSyncedRef = useRef(false);
  /** O texto cuja verificação está em curso; uma tecla nova descarta a anterior. */
  const pendingRef = useRef("");
  /** Temporizador da verificação agendada. */
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Copia o nome de utilizador do perfil para o campo quando o perfil chega do
  // servidor (uma única vez).
  useEffect(() => {
    if (profileSyncedRef.current || !profile) return;
    profileSyncedRef.current = true;
    setEditUsername(profile.username ?? "");
  }, [profile]);

  useEffect(() => () => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
  }, []);

  const current = (profile?.username ?? "").toLowerCase();
  const cleaned = editUsername.trim().toLowerCase();
  const usernameDirty = cleaned !== current;

  /** Pede a disponibilidade do nome escrito, depois de o validar no browser. */
  const checkUsername = useCallback(
    async (value: string) => {
      const candidate = value.trim().toLowerCase();
      if (candidate.length < USERNAME_MIN) {
        setUsernameStatus("invalid");
        setUsernameError(t("usernameTooShort"));
        return;
      }
      if (candidate.length > USERNAME_MAX || !USERNAME_PATTERN.test(candidate)) {
        setUsernameStatus("invalid");
        setUsernameError(t("usernameInvalidChars"));
        return;
      }
      setUsernameStatus("checking");
      setUsernameError("");
      try {
        const res = await authFetch(
          `/api/auth/check-username/?username=${encodeURIComponent(candidate)}`,
        );
        const data = res.ok ? await res.json().catch(() => null) : null;
        // Só conta a resposta do texto que o campo tem agora.
        if (pendingRef.current !== value) return;
        if (data?.available) {
          setUsernameStatus("available");
          setUsernameError("");
        } else {
          setUsernameStatus("taken");
          setUsernameError(t("usernameTaken"));
        }
      } catch {
        if (pendingRef.current !== value) return;
        setUsernameStatus("idle");
      }
    },
    [authFetch, t],
  );

  const handleSetUsername = useCallback(
    (value: string) => {
      setEditUsername(value);
      setUsernameStatus("idle");
      setUsernameError("");
      setUsernameSaved(false);
      pendingRef.current = value;
      if (debounceRef.current) clearTimeout(debounceRef.current);
      // O nome actual da conta não é verificado: está ocupado por ela própria e
      // a resposta seria "ocupado".
      if (value.trim().length === 0 || value.trim().toLowerCase() === current) return;
      debounceRef.current = setTimeout(() => void checkUsername(value), CHECK_DELAY);
    },
    [checkUsername, current],
  );

  const canSaveUsername = usernameDirty && usernameStatus === "available";

  /**
   * Grava o nome de utilizador. Com sucesso, actualiza o perfil local e avisa
   * as outras partes da app. Uma recusa do servidor fica assinalada no campo.
   */
  const handleSaveUsername = useCallback(async () => {
    if (!canSaveUsername) return;
    setIsSavingUsername(true);
    setUsernameError("");
    try {
      const username = cleaned;
      const res = await authFetch("/api/auth/me/", {
        method: "PATCH",
        json: { username },
      });
      if (!res.ok) {
        // 400 com o código do campo: o nome foi ocupado entre a verificação e
        // a gravação, ou tem caracteres que o servidor não aceita.
        const body = res.status === 400 ? await res.json().catch(() => null) : null;
        const codes: unknown = body?.extra?.field_codes?.username;
        const code = Array.isArray(codes) ? codes[0] : undefined;
        if (code === "username_taken") {
          setUsernameStatus("taken");
          setUsernameError(t("usernameTaken"));
        } else if (code === "username_invalid_chars") {
          setUsernameStatus("invalid");
          setUsernameError(t("usernameInvalidChars"));
        } else {
          setUsernameError(t("usernameSaveFailed"));
        }
        return;
      }
      setProfile((prev) => (prev ? { ...prev, username } : prev));
      notifyProfileUpdated({ username });
      setEditUsername(username);
      setUsernameStatus("idle");
      setUsernameSaved(true);
    } catch {
      setUsernameError(t("usernameSaveFailed"));
    } finally {
      setIsSavingUsername(false);
    }
  }, [canSaveUsername, cleaned, authFetch, setProfile, t]);

  /** Repõe o campo pelo valor gravado no perfil. */
  const discardUsernameChanges = useCallback(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    pendingRef.current = "";
    setEditUsername(profile?.username ?? "");
    setUsernameStatus("idle");
    setUsernameError("");
    setUsernameSaved(false);
  }, [profile]);

  return {
    editUsername,
    setEditUsername: handleSetUsername,
    usernameStatus,
    usernameError,
    isSavingUsername,
    usernameSaved,
    setUsernameSaved,
    canSaveUsername,
    handleSaveUsername,
    discardUsernameChanges,
  };
}
