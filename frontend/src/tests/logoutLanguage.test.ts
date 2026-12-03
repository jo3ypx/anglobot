/**
 * src/tests/logoutLanguage.test.ts
 *
 * Sair limpa o localStorage menos a língua das páginas de autenticação, que
 * fica a da conta que saiu (pages/auth/authLanguageStorage.ts), e
 * o hCaptcha aparece na língua da interface (lib/hcaptchaLanguage.ts).
 */
import { beforeEach, describe, expect, it } from "vitest";
import {
  AUTH_LANG_STORAGE_KEY,
  clearLocalStorageKeepingAuthLanguage,
} from "../pages/auth/authLanguageStorage";
import { hcaptchaLanguage } from "../lib/hcaptchaLanguage";

// Um localStorage em memória (o do executor pode não existir).
const store = new Map<string, string>();
/** A interface de localStorage que os testes põem no `window`, apoiada no mapa acima. */
const memoryStorage = {
  getItem: (key: string) => store.get(key) ?? null,
  setItem: (key: string, value: string) => void store.set(key, value),
  removeItem: (key: string) => void store.delete(key),
  clear: () => store.clear(),
};

describe("língua do login ao sair", () => {
  beforeEach(() => {
    store.clear();
    Object.defineProperty(window, "localStorage", { value: memoryStorage, configurable: true });
    store.set("anglobot_onboarding_active", "x");
    store.set(AUTH_LANG_STORAGE_KEY, "en");
  });

  it("fica a língua da conta que saiu, e o resto sai", () => {
    clearLocalStorageKeepingAuthLanguage("pt-PT");
    expect(store.get(AUTH_LANG_STORAGE_KEY)).toBe("pt-PT");
    expect(store.has("anglobot_onboarding_active")).toBe(false);
  });

  it("sem língua da conta, fica a que estava escolhida no login", () => {
    clearLocalStorageKeepingAuthLanguage(null);
    expect(store.get(AUTH_LANG_STORAGE_KEY)).toBe("en");
    expect(store.size).toBe(1);
  });
});

describe("língua do hCaptcha", () => {
  it("segue a língua da interface", () => {
    expect(hcaptchaLanguage("pt-PT")).toBe("pt");
    expect(hcaptchaLanguage("pt-BR")).toBe("pt");
    expect(hcaptchaLanguage("es")).toBe("es");
    expect(hcaptchaLanguage("en-US")).toBe("en");
  });
});
