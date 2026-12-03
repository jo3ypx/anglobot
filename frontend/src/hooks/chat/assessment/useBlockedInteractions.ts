/**
 * src/hooks/chat/assessment/useBlockedInteractions.ts
 *
 * Bloqueios activos durante uma avaliação: atalhos de teclado (ver
 * `blockedShortcuts.ts`); copiar, cortar e colar por qualquer via (eventos do
 * browser); menu de contexto; e selecção de texto fora dos campos de escrita.
 */
import { useEffect } from "react";
import { isBlockedShortcut } from "./blockedShortcuts";

/** id do `<style>` que desliga a selecção de texto. */
const NO_SELECT_STYLE_ID = "exam-no-select";

/**
 * Três efeitos independentes, todos ligados enquanto `active` for verdadeiro
 * e todos desfeitos ao desligar: os atalhos na janela, os eventos de
 * transferência e de menu no documento, e uma folha de estilo acrescentada ao
 * `<head>` que desliga a selecção em todo o lado menos nos campos de escrita.
 *
 * @param active A avaliação está a decorrer.
 */
export function useBlockedInteractions(active: boolean): void {
  useEffect(() => {
    if (!active) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      if (isBlockedShortcut(e)) e.preventDefault();
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [active]);

  useEffect(() => {
    if (!active) return;

    const block = (e: Event) => e.preventDefault();

    document.addEventListener("copy", block);
    document.addEventListener("cut", block);
    document.addEventListener("paste", block);
    document.addEventListener("contextmenu", block);

    return () => {
      document.removeEventListener("copy", block);
      document.removeEventListener("cut", block);
      document.removeEventListener("paste", block);
      document.removeEventListener("contextmenu", block);
    };
  }, [active]);

  // Selecção de texto só dentro de input e textarea.
  useEffect(() => {
    if (!active) return;

    const style = document.createElement("style");
    style.id = NO_SELECT_STYLE_ID;
    style.textContent = `
      * {
        -webkit-user-select: none !important;
        user-select: none !important;
      }
      input, textarea {
        -webkit-user-select: text !important;
        user-select: text !important;
      }
    `;
    document.head.appendChild(style);

    return () => {
      document.getElementById(NO_SELECT_STYLE_ID)?.remove();
    };
  }, [active]);
}
