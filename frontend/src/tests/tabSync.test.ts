/**
 * src/tests/tabSync.test.ts
 *
 * Aviso de mudança de sessão entre separadores (lib/tabSync.ts): quem muda a
 * sessão publica a mudança, os outros separadores recebem-na, e sair para o
 * login recarrega a página em vez de navegar com o React Router — era isso que
 * deixava o formulário de registo preenchido por baixo do modal.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { announceAuthChange, leaveToLogin, listenToAuthChanges } from "../lib/tabSync";

describe("tabSync", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  /** BroadcastChannel falso, partilhado por todos os "separadores" do teste. */
  const stubChannel = () => {
    const listeners = new Set<(event: MessageEvent) => void>();
    const instances: Array<{ closed: boolean }> = [];
    class FakeChannel {
      private handler: ((event: MessageEvent) => void) | null = null;
      constructor() {
        instances.push(this as unknown as { closed: boolean });
      }
      postMessage(data: unknown) {
        listeners.forEach((listener) => listener({ data } as MessageEvent));
      }
      addEventListener(_type: string, handler: (event: MessageEvent) => void) {
        this.handler = handler;
        listeners.add(handler);
      }
      removeEventListener() {
        if (this.handler) listeners.delete(this.handler);
      }
      close() {}
    }
    vi.stubGlobal("BroadcastChannel", FakeChannel);
    return { listeners };
  };

  it("the other tabs receive the change", () => {
    stubChannel();
    const seen: string[] = [];
    const stop = listenToAuthChanges((change) => seen.push(change));

    announceAuthChange("logged-out");
    announceAuthChange("registered");
    expect(seen).toEqual(["logged-out", "registered"]);

    stop();
    announceAuthChange("back-to-login");
    expect(seen).toEqual(["logged-out", "registered"]);
  });

  it("leaving to the login reloads the page and warns the others", () => {
    stubChannel();
    const seen: string[] = [];
    listenToAuthChanges((change) => seen.push(change));
    const replace = vi.fn();
    vi.stubGlobal("location", { ...window.location, replace });

    leaveToLogin();

    expect(seen).toEqual(["back-to-login"]);
    // recarregamento completo: o estado do formulário de registo não sobrevive
    expect(replace).toHaveBeenCalledWith("/login");
  });

  it("without BroadcastChannel nothing breaks", () => {
    vi.stubGlobal("BroadcastChannel", undefined);
    const stop = listenToAuthChanges(() => {
      throw new Error("não devia ser chamado");
    });
    expect(() => announceAuthChange("logged-out")).not.toThrow();
    expect(() => stop()).not.toThrow();
  });
});
