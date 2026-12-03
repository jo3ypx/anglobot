/**
 * src/hooks/dashboard/profile/settings/useNameSettings.ts
 *
 * Secção "Nome" das definições do perfil: edição do primeiro e último
 * nome, validação por campo e gravação em `PATCH /api/auth/me/`.
 */
import { useState, useEffect, useRef, useCallback, type Dispatch, type SetStateAction } from "react";
import { useAuthFetch } from "../../../auth/useAuthFetch";
import { useTranslation } from "../../../i18n/useTranslation";
import { notifyProfileUpdated } from "../../shared/useProfileSync";
import type { UserProfile } from "../profileTypes";

/** Os dois campos do nome, a sua validação e a gravação. */
export interface UseNameSettingsReturn {
  /** O que está escrito no campo do primeiro nome. */
  editFirstName: string;
  /** O que está escrito no campo do último nome. */
  editLastName: string;
  /** Altera o campo e limpa os erros de validação. */
  setEditFirstName: (v: string) => void;
  /** Altera o campo e limpa os erros de validação. */
  setEditLastName: (v: string) => void;
  /** true quando algum dos campos, sem espaços nas pontas, difere do perfil. */
  nameDirty: boolean;
  /** true enquanto a gravação está a decorrer. */
  isSavingName: boolean;
  /** true depois de gravar; abre o alerta de sucesso até ser fechado. */
  nameSaved: boolean;
  /** Escreve o estado de gravado, usado para fechar o alerta. */
  setNameSaved: Dispatch<SetStateAction<boolean>>;
  /** true depois de uma falha a gravar; abre o alerta de erro até ser fechado. */
  nameSaveFailed: boolean;
  /** Escreve o estado de falha, usado para fechar o alerta. */
  setNameSaveFailed: Dispatch<SetStateAction<boolean>>;
  /** Valida os dois campos e grava o nome. */
  handleSaveName: () => Promise<void>;
  /** Mensagem de erro de cada campo, preenchida enquanto se escreve. */
  nameFieldErrors: { firstName?: string; lastName?: string };
  /**
   * true com alterações e os dois campos válidos. O apelido em branco é
   * válido: é opcional, e apagá-lo é por si só uma alteração a gravar.
   */
  canSaveName: boolean;
  /** Repõe os campos pelos valores do perfil e limpa os erros e os alertas. */
  discardNameChanges: () => void;
}

/**
 * Nome válido: começa por uma letra (incluindo acentuadas) e só tem
 * letras, espaços, hífens e apóstrofos.
 */
const NAME_PATTERN = /^[\p{L}][\p{L}\s'-]*$/u;

/**
 * Espera antes de mostrar o erro de um campo, em milissegundos. O mesmo valor
 * da verificação do nome de utilizador (useUsernameSettings.ts): sem ele, a
 * primeira letra escrita num campo vazio acendia logo "demasiado curto".
 *
 * Exportada porque o teste tem de esperar por ela: com o número escrito de novo
 * no teste, mudá-lo aqui deixava o teste a medir a espera antiga e a falhar sem
 * que nada no ecrã estivesse errado.
 */
export const CHECK_DELAY = 800;

/**
 * Reúne a edição, a validação e a gravação do nome.
 *
 * @param profile O perfil, de onde vêm os valores iniciais dos campos.
 * @param setProfile Escreve o perfil, para a gravação o actualizar.
 */
export function useNameSettings(
  profile: UserProfile | null,
  setProfile: Dispatch<SetStateAction<UserProfile | null>>,
): UseNameSettingsReturn {
  const authFetch = useAuthFetch();

  const { t } = useTranslation();

  const [editFirstName, setEditFirstName] = useState(profile?.first_name ?? "");
  const [editLastName, setEditLastName] = useState(profile?.last_name ?? "");
  const [isSavingName, setIsSavingName] = useState(false);
  const [nameSaved, setNameSaved] = useState(false);
  const [nameSaveFailed, setNameSaveFailed] = useState(false);
  const profileSyncedRef = useRef(false);
  const checkTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const [nameFieldErrors, setNameFieldErrors] = useState<{
    firstName?: string;
    lastName?: string;
  }>({});

  /** Devolve a mensagem de erro do primeiro nome, ou undefined se for válido. */
  const validateFirstName = useCallback(
    (value: string): string | undefined => {
      const trimmed = value.trim();
      if (!trimmed) return t("nameRequired");
      if (trimmed.length < 2) return t("nameTooShort");
      if (!NAME_PATTERN.test(trimmed)) return t("nameInvalidChars");
      return undefined;
    },
    [t],
  );

  /**
   * O mesmo para o apelido, que é opcional: em branco é válido, e o campo
   * anuncia-o ao aluno (i18n `lastNamePlaceholder`: «Last name (optional)»).
   * Escrito, segue as mesmas regras de comprimento e de caracteres.
   */
  const validateLastName = useCallback(
    (value: string): string | undefined =>
      value.trim() ? validateFirstName(value) : undefined,
    [validateFirstName],
  );

  // O temporizador da validação não sobrevive ao fecho do modal.
  useEffect(
    () => () => {
      if (checkTimerRef.current) clearTimeout(checkTimerRef.current);
    },
    [],
  );

  // Copia o nome do perfil para os campos quando o perfil chega do servidor (uma única vez).
  useEffect(() => {
    if (profileSyncedRef.current || !profile) return;
    profileSyncedRef.current = true;
    setEditFirstName(profile.first_name ?? "");
    setEditLastName(profile.last_name ?? "");
  }, [profile]);

  const nameDirty =
    editFirstName.trim() !== (profile?.first_name ?? "") ||
    editLastName.trim() !== (profile?.last_name ?? "");

  /**
   * Marca o erro de um campo pouco depois de o aluno parar de escrever.
   *
   * O erro tem de aparecer aqui e não ao gravar: o botão está desactivado
   * enquanto um campo for inválido (`canSaveName`), por isso uma validação só
   * no `handleSaveName` nunca chegaria a correr e o aluno ficava com o botão
   * apagado sem saber porquê.
   */
  const scheduleCheck = useCallback(
    (campo: "firstName" | "lastName", valor: string) => {
      if (checkTimerRef.current) clearTimeout(checkTimerRef.current);
      checkTimerRef.current = setTimeout(() => {
        const erro =
          campo === "firstName" ? validateFirstName(valor) : validateLastName(valor);
        setNameFieldErrors((anteriores) => ({ ...anteriores, [campo]: erro }));
      }, CHECK_DELAY);
    },
    [validateFirstName, validateLastName],
  );

  const handleSetFirstName = useCallback(
    (v: string) => {
      setEditFirstName(v);
      // O erro sai de imediato e volta, se for caso disso, depois da espera:
      // assim não fica escrito um erro que a tecla seguinte já corrigiu.
      setNameFieldErrors((anteriores) => ({ ...anteriores, firstName: undefined }));
      scheduleCheck("firstName", v);
    },
    [scheduleCheck],
  );
  const handleSetLastName = useCallback(
    (v: string) => {
      setEditLastName(v);
      setNameFieldErrors((anteriores) => ({ ...anteriores, lastName: undefined }));
      scheduleCheck("lastName", v);
    },
    [scheduleCheck],
  );

  const canSaveName =
    nameDirty &&
    !validateFirstName(editFirstName) &&
    !validateLastName(editLastName);

  /**
   * Valida e grava o nome. Com sucesso, actualiza o perfil local, avisa as
   * outras partes da app (`notifyProfileUpdated`) e abre o alerta de
   * sucesso. Se o pedido falhar, o nome local não muda e abre o alerta de
   * erro.
   */
  const handleSaveName = useCallback(async () => {
    // A mesma guarda do nome de utilizador: os campos já foram validados
    // enquanto se escrevia, e é isso que o `canSaveName` resume.
    if (!canSaveName) return;
    setNameFieldErrors({});

    setIsSavingName(true);
    try {
      const first_name = editFirstName.trim();
      const last_name = editLastName.trim();
      const res = await authFetch("/api/auth/me/", {
        method: "PATCH",
        json: { first_name, last_name },
      });
      if (!res.ok) throw new Error("Failed to save name");
      setProfile((prev) => (prev ? { ...prev, first_name, last_name } : prev));
      notifyProfileUpdated({ first_name, last_name });
      setNameSaved(true);
    } catch {
      setNameSaveFailed(true);
    } finally {
      setIsSavingName(false);
    }
  }, [canSaveName, editFirstName, editLastName, setProfile, authFetch]);

  /**
   * Repõe os campos pelos valores gravados no perfil. Chamado ao fechar o
   * modal: o que ficou escrito sem se carregar em gravar não é uma alteração
   * da conta e não sobrevive à saída.
   */
  const discardNameChanges = useCallback(() => {
    if (checkTimerRef.current) clearTimeout(checkTimerRef.current);
    setEditFirstName(profile?.first_name ?? "");
    setEditLastName(profile?.last_name ?? "");
    setNameFieldErrors({});
    setNameSaved(false);
    setNameSaveFailed(false);
  }, [profile]);

  return {
    editFirstName,
    editLastName,
    setEditFirstName: handleSetFirstName,
    setEditLastName: handleSetLastName,
    nameDirty,
    isSavingName,
    nameSaved,
    setNameSaved,
    nameSaveFailed,
    setNameSaveFailed,
    handleSaveName,
    nameFieldErrors,
    canSaveName,
    discardNameChanges,
  };
}
