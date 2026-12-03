/**
 * src/hooks/dashboard/profile/settings/useLanguageSettings.ts
 *
 * As duas secções de língua das definições do perfil: menu de línguas e
 * gravação imediata da escolha em `PATCH /api/auth/me/`.
 *
 * O mesmo hook serve as duas, pelo campo que recebe:
 *  - `ui_language`, a língua em que a interface é apresentada. Gravá-la
 *    muda a interface na hora (`setProfileLanguage`);
 *  - `native_language`, a língua materna do aluno, que é o destino do botão
 *    *Translate* das mensagens do bot. Gravá-la **não** mexe na interface.
 */
import { useState, useEffect, useRef, useCallback, type Dispatch, type SetStateAction } from "react";
import { useAuthFetch } from "../../../auth/useAuthFetch";
import { setProfileLanguage } from "../../../../i18n/language";
import type { NativeLanguage } from "../../../../context/OnboardingContext";
import type { UserProfile } from "../profileTypes";

/** Qual das duas línguas do perfil esta instância do hook trata. */
export type LanguageField = "ui_language" | "native_language";

/** A língua com que cada campo fica quando a conta ainda não tem valor. */
const FALLBACK_BY_FIELD: Record<LanguageField, NativeLanguage> = {
  ui_language: "en",
  native_language: "pt-PT",
};

/** O menu de línguas e a gravação da escolha. */
export interface UseLanguageSettingsReturn {
  /** Língua mostrada como escolhida (a do perfil, até gravar outra). */
  selectedLang: NativeLanguage;
  /** true com o menu aberto. */
  isDropdownOpen: boolean;
  /** Contentor do menu; um clique fora dele fecha o menu. */
  dropdownRef: React.RefObject<HTMLDivElement | null>;
  /** Abre e fecha o menu. */
  setIsDropdownOpen: (v: boolean) => void;
  /** true enquanto a gravação está a decorrer. */
  isSavingLanguage: boolean;
  /** true depois de gravar; abre o alerta de sucesso até ser fechado. */
  languageSaved: boolean;
  /** Escreve o estado de gravado, usado para fechar o alerta. */
  setLanguageSaved: Dispatch<SetStateAction<boolean>>;
  /** true depois de uma falha a gravar; abre o alerta de erro até ser fechado. */
  languageSaveFailed: boolean;
  /** Escreve o estado de falha, usado para fechar o alerta. */
  setLanguageSaveFailed: Dispatch<SetStateAction<boolean>>;
  /** Escolhe uma língua, grava-a e muda logo a língua da interface. */
  handleSelectLanguage: (lang: NativeLanguage) => Promise<void>;
}

/**
 * Reúne o menu de línguas e a gravação imediata da escolha.
 *
 * @param profile O perfil, de onde vem a língua mostrada como escolhida.
 * @param setProfile Escreve o perfil, para a gravação o actualizar.
 * @param field Qual das duas línguas do perfil se está a tratar.
 */
export function useLanguageSettings(
  profile: UserProfile | null,
  setProfile: Dispatch<SetStateAction<UserProfile | null>>,
  field: LanguageField = "ui_language",
): UseLanguageSettingsReturn {
  const authFetch = useAuthFetch();
  const fallback = FALLBACK_BY_FIELD[field];

  const [selectedLang, setSelectedLang] = useState<NativeLanguage>(
    profile?.[field] ?? fallback,
  );
  const profileSyncedRef = useRef(false);

  // Copia a língua do perfil quando o perfil chega do servidor (uma única vez).
  useEffect(() => {
    if (profileSyncedRef.current || !profile) return;
    profileSyncedRef.current = true;
    setSelectedLang(profile[field] ?? fallback);
  }, [profile, field, fallback]);

  const [isDropdownOpen, setIsDropdownOpen] = useState(false);
  const [isSavingLanguage, setIsSavingLanguage] = useState(false);
  const [languageSaved, setLanguageSaved] = useState(false);
  const [languageSaveFailed, setLanguageSaveFailed] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  // Fecha o menu com um clique fora dele.
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(event.target as Node)
      ) {
        setIsDropdownOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  /**
   * Fecha o menu e grava a língua escolhida, se for diferente da do perfil.
   * Com sucesso, actualiza o perfil local, muda a língua da interface e
   * abre o alerta de sucesso. Se o pedido falhar, a escolha não muda e abre o
   * alerta de erro.
   */
  const handleSelectLanguage = useCallback(
    async (lang: NativeLanguage) => {
      setIsDropdownOpen(false);
      if (lang === profile?.[field]) {
        setSelectedLang(lang);
        return;
      }
      setIsSavingLanguage(true);
      try {
        const res = await authFetch("/api/auth/me/", {
          method: "PATCH",
          json: { [field]: lang },
        });
        if (!res.ok) throw new Error("Failed to save language");
        setSelectedLang(lang);
        setProfile((prev) => (prev ? { ...prev, [field]: lang } : prev));
        // Só a língua da interface muda o que se vê. A materna é o destino
        // das traduções e não mexe no idioma dos ecrãs.
        if (field === "ui_language") setProfileLanguage(lang);
        setLanguageSaved(true);
      } catch {
        setLanguageSaveFailed(true);
      } finally {
        setIsSavingLanguage(false);
      }
    },
    [profile, setProfile, authFetch, field],
  );

  return {
    selectedLang,
    isDropdownOpen,
    dropdownRef,
    setIsDropdownOpen,
    isSavingLanguage,
    languageSaved,
    setLanguageSaved,
    languageSaveFailed,
    setLanguageSaveFailed,
    handleSelectLanguage,
  };
}
