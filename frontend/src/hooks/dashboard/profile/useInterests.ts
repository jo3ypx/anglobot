/**
 * src/hooks/dashboard/profile/useInterests.ts
 *
 * Edição e gravação dos interesses do perfil (`PATCH /api/auth/me/`). Com
 * menos de 2 não grava (lib/interestsRule.ts). Com sucesso,
 * `interestsSaved` fica true até o alerta ser fechado ou a selecção voltar a
 * ser editada. Um erro de validação do servidor (`interests_too_few`) fica em
 * `interestsError` (chave de i18n), junto aos interesses, sem perder a
 * escolha; qualquer outra falha abre o alerta de erro (`interestsSaveFailed`).
 */

import { useState, useEffect, useRef } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { fieldErrorKey, readApiError } from "../../../lib/apiErrors";
import { interestsMissing } from "../../../lib/interestsRule";
import type { UserProfile } from "./profileTypes";

/** A selecção de interesses em edição e o que a grava. */
export interface UseInterestsReturn {
  /** Os interesses escolhidos neste momento, ainda por gravar. */
  editInterests: string[];
  /** true enquanto a gravação está a decorrer. */
  savingInterests: boolean;
  /** true depois de gravar; abre o alerta de sucesso até ser fechado. */
  interestsSaved: boolean;
  /** Escreve o estado de gravado, usado para fechar o alerta. */
  setInterestsSaved: React.Dispatch<React.SetStateAction<boolean>>;
  /** true depois de uma falha a gravar; abre o alerta de erro até ser fechado. */
  interestsSaveFailed: boolean;
  /** Escreve o estado de falha, usado para fechar o alerta. */
  setInterestsSaveFailed: React.Dispatch<React.SetStateAction<boolean>>;
  /** Erro de validação do servidor (chave de i18n), ou null. */
  interestsError: string | null;
  /** Acrescenta ou tira um interesse da selecção. */
  toggleInterest: (slug: string) => void;
  /** Grava a selecção; não faz nada enquanto faltarem interesses. */
  handleSaveInterests: () => Promise<void>;
  /** Escreve a selecção inteira de uma vez. */
  setEditInterests: React.Dispatch<React.SetStateAction<string[]>>;
}

/**
 * Reúne a edição e a gravação dos interesses do perfil.
 *
 * @param initialInterests Os interesses do perfil, copiados assim que chegam.
 * @param setProfile Escreve o perfil, para a gravação o actualizar.
 */
export function useInterests(
  initialInterests: string[],
  setProfile: React.Dispatch<React.SetStateAction<UserProfile | null>>,
): UseInterestsReturn {
  const authFetch = useAuthFetch();

  const [editInterests, setEditInterests] = useState<string[]>([]);
  const [savingInterests, setSavingInterests] = useState(false);
  const [interestsSaved, setInterestsSaved] = useState(false);
  const [interestsSaveFailed, setInterestsSaveFailed] = useState(false);
  const [interestsError, setInterestsError] = useState<string | null>(null);
  const initializedRef = useRef(false);

  // Copia os interesses do perfil quando chegam do servidor (uma única vez).
  useEffect(() => {
    if (initializedRef.current || initialInterests.length === 0) return;
    initializedRef.current = true;
    setEditInterests(initialInterests);
  }, [initialInterests]);

  const toggleInterest = (slug: string) => {
    // Editar a selecção fecha o estado de gravado, para o botão de gravar voltar
    // a ficar activo.
    setInterestsSaved(false);
    setInterestsError(null);
    setEditInterests((prev) =>
      prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug],
    );
  };

  const handleSaveInterests = async () => {
    if (interestsMissing(editInterests.length) > 0) return;
    setSavingInterests(true);
    try {
      const res = await authFetch("/api/auth/me/", {
        method: "PATCH",
        json: { interests: editInterests },
      });
      if (res.status === 400) {
        const field = fieldErrorKey(await readApiError(res), "interests");
        if (field) {
          setInterestsError(field);
          return;
        }
      }
      if (!res.ok) throw new Error("Failed to save interests");
      setProfile((prev) =>
        prev ? { ...prev, interests: editInterests } : prev,
      );
      setInterestsSaved(true);
    } catch {
      setInterestsSaveFailed(true);
    } finally {
      setSavingInterests(false);
    }
  };

  return {
    editInterests,
    savingInterests,
    interestsSaved,
    setInterestsSaved,
    interestsSaveFailed,
    setInterestsSaveFailed,
    interestsError,
    toggleInterest,
    handleSaveInterests,
    setEditInterests,
  };
}
