/**
 * src/tests/loadPathStorage.test.ts
 *
 * As duas marcas que o arranque da aplicação lê antes de desenhar:
 *
 *   - lib/onboardingCache.ts — o `onboarding_completed` do perfil, que o
 *     ProtectedRoute lê para decidir se deixa passar;
 *   - lib/sessionHint.ts — se este browser já teve sessão, que o PublicRoute
 *     lê para decidir se espera pela renovação antes de desenhar o
 *     formulário de entrada.
 *
 * Nenhuma das duas é autenticação. O que se verifica aqui é que nenhuma
 * inventa um valor que o servidor não deu, que ambas saem com a limpeza do
 * armazenamento respectivo, e que ambas sobrevivem a não haver armazenamento.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  ONBOARDING_CACHE_KEY,
  readOnboardingCompleted,
  writeOnboardingCompleted,
} from "../lib/onboardingCache";
import {
  SESSION_HINT_KEY,
  forgetSession,
  hasSessionHint,
  rememberSession,
} from "../lib/sessionHint";

describe("a cache do onboarding", () => {
  beforeEach(() => {
    sessionStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("sem nada guardado devolve null, e não um palpite", () => {
    // `null` e não `false`: o ProtectedRoute distingue "ainda não sei" de "o
    // servidor disse que não", e só o segundo manda para o onboarding.
    expect(readOnboardingCompleted()).toBeNull();
  });

  it("devolve o que foi escrito, nos dois sentidos", () => {
    writeOnboardingCompleted(true);
    expect(readOnboardingCompleted()).toBe(true);

    writeOnboardingCompleted(false);
    expect(readOnboardingCompleted()).toBe(false);
  });

  it("escreve na chave que o ProtectedRoute lê", () => {
    writeOnboardingCompleted(true);
    expect(sessionStorage.getItem(ONBOARDING_CACHE_KEY)).toBe("true");
  });

  it("sai com o sessionStorage limpo, que é o que o logout faz", () => {
    writeOnboardingCompleted(true);
    sessionStorage.clear();
    expect(readOnboardingCompleted()).toBeNull();
  });

  it("um armazenamento que lança deixa a leitura em null", () => {
    // Modo privado com armazenamento bloqueado: quem chama volta a perguntar
    // ao servidor, em vez de a leitura lançar no arranque.
    //
    // O espião vai ao objecto e não a Storage.prototype: o tests/setup.ts
    // substitui window.sessionStorage por um objecto simples, que não herda
    // desse protótipo.
    vi.spyOn(window.sessionStorage, "getItem").mockImplementation(() => {
      throw new Error("bloqueado");
    });
    expect(readOnboardingCompleted()).toBeNull();
  });

  it("um armazenamento que lança não impede a escrita de terminar", () => {
    vi.spyOn(window.sessionStorage, "setItem").mockImplementation(() => {
      throw new Error("bloqueado");
    });
    expect(() => writeOnboardingCompleted(true)).not.toThrow();
  });
});

describe("a marca de sessão do browser", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("um browser onde nunca ninguém entrou não tem marca", () => {
    expect(hasSessionHint()).toBe(false);
  });

  it("fica marcada depois de uma sessão, e sai quando é esquecida", () => {
    rememberSession();
    expect(hasSessionHint()).toBe(true);

    forgetSession();
    expect(hasSessionHint()).toBe(false);
  });

  it("desaparece com o localStorage limpo, que é o que o logout faz", () => {
    // O logout passa por clearLocalStorageKeepingAuthLanguage(), que limpa o
    // localStorage todo menos a língua.
    rememberSession();
    localStorage.clear();
    expect(hasSessionHint()).toBe(false);
  });

  it("guarda um booleano e mais nada", () => {
    rememberSession();
    expect(localStorage.getItem(SESSION_HINT_KEY)).toBe("1");
  });

  it("um valor estranho na chave não conta como sessão", () => {
    localStorage.setItem(SESSION_HINT_KEY, "talvez");
    expect(hasSessionHint()).toBe(false);
  });

  it("sem armazenamento assume que pode haver sessão", () => {
    // `true` é o valor conservador: a guarda espera. O contrário mostrava o
    // formulário a quem tem sessão aberta.
    //
    // O espião vai ao objecto e não a Storage.prototype: o tests/setup.ts
    // substitui window.localStorage por um objecto simples, que não herda
    // desse protótipo.
    vi.spyOn(window.localStorage, "getItem").mockImplementation(() => {
      throw new Error("bloqueado");
    });
    expect(hasSessionHint()).toBe(true);
  });
});
