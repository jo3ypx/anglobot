/**
 * src/tests/setup.ts
 * Executado antes de cada ficheiro de testes.
 */
import "@testing-library/jest-dom/vitest";
// Regista as áreas de textos de trás da autenticação (i18n/appTranslations.ts).
// Na aplicação quem as carrega é o appPage() de App.tsx, antes de montar a
// página; os testes montam os componentes directamente, e sem este import o
// `t()` devolveria o nome cru de cada chave dessas áreas.
import "../i18n/appTranslations";
import { afterEach, vi } from "vitest";
import { cleanup } from "@testing-library/react";

// Limpa o DOM após cada teste
afterEach(() => {
  cleanup();
});

// Mock do window.history.pushState — evita warnings do jsdom
const originalPushState = window.history.pushState.bind(window.history);
window.history.pushState = (
  state: unknown,
  title: string,
  url?: string | null,
) => {
  try {
    originalPushState(state, title, url ?? window.location.href);
  } catch {
    // jsdom pode rejeitar alguns URLs — ignorar silenciosamente
  }
};

// Mock do matchMedia (não existe no jsdom)
Object.defineProperty(window, "matchMedia", {
  writable: true,
  value: vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
});

// Mock do navigator.language
Object.defineProperty(navigator, "language", {
  writable: true,
  value: "en",
});

// Mock do navigator.sendBeacon
Object.defineProperty(navigator, "sendBeacon", {
  writable: true,
  value: vi.fn().mockReturnValue(true),
});

// Mock do sessionStorage
const sessionStorageMock = (() => {
  let store: Record<string, string> = {};
  return {
    getItem: (key: string) => store[key] ?? null,
    setItem: (key: string, value: string) => { store[key] = value; },
    removeItem: (key: string) => { delete store[key]; },
    clear: () => { store = {}; },
  };
})();
Object.defineProperty(window, "sessionStorage", { value: sessionStorageMock });

// Mock do localStorage
const localStorageMock = (() => {
  let store: Record<string, string> = {};
  return {
    getItem: (key: string) => store[key] ?? null,
    setItem: (key: string, value: string) => { store[key] = value; },
    removeItem: (key: string) => { delete store[key]; },
    clear: () => { store = {}; },
  };
})();
Object.defineProperty(window, "localStorage", { value: localStorageMock });

// Mock do hCaptcha
vi.mock("@hcaptcha/react-hcaptcha", () => ({
  default: ({ onVerify }: { onVerify: (token: string) => void }) => {
    setTimeout(() => onVerify("test-captcha-token"), 0);
    return null;
  },
}));

// Mock do document.fullscreenElement e requestFullscreen
Object.defineProperty(document, "fullscreenElement", {
  writable: true,
  value: null,
});
Object.defineProperty(document.documentElement, "requestFullscreen", {
  writable: true,
  value: vi.fn().mockResolvedValue(undefined),
});
Object.defineProperty(document, "exitFullscreen", {
  writable: true,
  value: vi.fn().mockResolvedValue(undefined),
});

// Silencia erros de console esperados nos testes
const originalConsoleError = console.error;
console.error = (...args: unknown[]) => {
  const msg = args[0]?.toString() ?? "";
  if (
    msg.includes("Warning: ReactDOM.render") ||
    msg.includes("act(") ||
    msg.includes("Not implemented: navigation")
  ) {
    return;
  }
  originalConsoleError(...args);
};
