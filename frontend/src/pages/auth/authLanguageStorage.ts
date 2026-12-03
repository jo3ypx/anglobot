/**
 * src/pages/auth/authLanguageStorage.ts
 *
 * Língua de apresentação das páginas de autenticação, guardada em
 * localStorage. Está num ficheiro próprio porque um ficheiro que exporta
 * um componente não deve exportar outras constantes ou funções (regra
 * react-refresh/only-export-components).
 */
import type { RawLanguageChoice } from "../../i18n/language";

/** Chave de localStorage com a língua escolhida nas páginas de autenticação. */
export const AUTH_LANG_STORAGE_KEY = "anglobot_auth_display_lang";

/** Línguas disponíveis nas páginas de autenticação. */
export const AUTH_LANGUAGE_OPTIONS: RawLanguageChoice[] = ["en", "pt-PT", "pt-BR", "es"];

/**
 * Limpa o localStorage ao sair, menos a língua das páginas de autenticação.
 *
 * @param lang Língua da interface da conta que sai, para o ecrã de login não
 *   mudar de língua; a null, mantém a que já lá estava. Um valor que não seja
 *   uma das opções não é reposto.
 */
export const clearLocalStorageKeepingAuthLanguage = (lang: RawLanguageChoice | null): void => {
  try {
    const kept = lang ?? (window.localStorage.getItem(AUTH_LANG_STORAGE_KEY) as RawLanguageChoice | null);
    window.localStorage.clear();
    if (kept && AUTH_LANGUAGE_OPTIONS.includes(kept)) window.localStorage.setItem(AUTH_LANG_STORAGE_KEY, kept);
  } catch {
    /* sem localStorage: nada a limpar */
  }
};

/**
 * Lê a língua escolhida numa visita anterior. Só afecta as páginas de
 * autenticação, não a conta.
 *
 * @returns A língua guardada, se for uma das opções; "en" caso contrário.
 */
export const getInitialAuthLanguage = (): RawLanguageChoice => {
  const saved = window.localStorage.getItem(AUTH_LANG_STORAGE_KEY) as RawLanguageChoice | null;
  return saved && AUTH_LANGUAGE_OPTIONS.includes(saved) ? saved : "en";
};
