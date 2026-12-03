/**
 * src/hooks/pwa/useInstallPrompt.ts
 *
 * Guarda o pedido de instalação que o browser dispara e devolve-o como uma
 * função, para a aplicação poder ter um botão em vez de dizer ao aluno que
 * procure um aviso do browser.
 *
 * O evento `beforeinstallprompt` só existe nos browsers baseados em Chromium.
 * O browser dispara-o uma vez, quando decide que a página pode ser instalada,
 * e a partir daí **é a página que decide quando mostrar o pedido**: se o
 * evento não for guardado, o aluno fica sem nenhuma forma de instalar a não
 * ser pelo menu do browser.
 *
 * O Safari não dispara este evento e não tem forma de o substituir: no iPhone
 * e no iPad a instalação passa sempre por Partilhar → Adicionar ao ecrã
 * principal, feito à mão. É por isso que `canPrompt` fica a false aí, e quem
 * usa este hook tem de continuar a mostrar as instruções.
 */

import { useCallback, useEffect, useState } from "react";

/**
 * O evento `beforeinstallprompt`, que não está nos tipos do DOM por não
 * pertencer a nenhuma norma.
 */
interface BeforeInstallPromptEvent extends Event {
  /** Mostra o pedido de instalação do browser. Só pode ser chamado uma vez. */
  prompt: () => Promise<void>;
  /** O que o utilizador respondeu ao pedido. */
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

/** O que o hook devolve. */
export interface InstallPromptInfo {
  /** true quando há um pedido guardado e o botão de instalar faz alguma coisa. */
  canPrompt: boolean;
  /**
   * Mostra o pedido do browser e devolve true se o aluno aceitou instalar.
   * Sem pedido guardado devolve false sem fazer nada.
   */
  promptInstall: () => Promise<boolean>;
}

/**
 * Guarda o `beforeinstallprompt` enquanto a aplicação não estiver instalada.
 *
 * O `preventDefault()` é o que impede o browser de mostrar o seu próprio aviso
 * e o que dá à página o direito de o mostrar depois. Sem ele, o pedido
 * guardado já não serve.
 */
export function useInstallPrompt(): InstallPromptInfo {
  const [deferred, setDeferred] = useState<BeforeInstallPromptEvent | null>(null);

  useEffect(() => {
    const onBeforeInstallPrompt = (event: Event) => {
      event.preventDefault();
      setDeferred(event as BeforeInstallPromptEvent);
    };
    // Depois de instalada não há mais nada para pedir, e o pedido guardado
    // deixa de ser válido.
    const onInstalled = () => setDeferred(null);

    window.addEventListener("beforeinstallprompt", onBeforeInstallPrompt);
    window.addEventListener("appinstalled", onInstalled);
    return () => {
      window.removeEventListener("beforeinstallprompt", onBeforeInstallPrompt);
      window.removeEventListener("appinstalled", onInstalled);
    };
  }, []);

  const promptInstall = useCallback(async (): Promise<boolean> => {
    if (!deferred) return false;
    // Um pedido só pode ser mostrado uma vez: gasto, sai daqui, aceite ou
    // recusado. O browser dispara um `beforeinstallprompt` novo mais à frente
    // se ainda houver condições para instalar.
    setDeferred(null);
    try {
      await deferred.prompt();
      const { outcome } = await deferred.userChoice;
      return outcome === "accepted";
    } catch {
      return false;
    }
  }, [deferred]);

  return { canPrompt: deferred !== null, promptInstall };
}
