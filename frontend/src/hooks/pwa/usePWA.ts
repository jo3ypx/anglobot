/**
 * src/hooks/pwa/usePWA.ts
 *
 * Detecta o ambiente de execução:
 * - desktop: browser normal em desktop
 * - mobile-pwa: app instalada em mobile (standalone)
 * - mobile-browser: browser normal em mobile
 *
 * Usado para bloquear o exame em mobile sem PWA.
 */

import { useState, useEffect } from "react";

/** Onde a app está a correr: desktop, app instalada ou browser de telemóvel. */
export type PWAEnvironment = "desktop" | "mobile-pwa" | "mobile-browser";

/** O que se sabe do ambiente de execução. */
export interface PWAInfo {
  /** O ambiente, tirado de `isMobile` e `isStandalone`. */
  environment: PWAEnvironment;
  /** true quando o user agent é de um telemóvel ou tablet. */
  isMobile: boolean;
  /** true quando a app corre instalada, fora do browser. */
  isStandalone: boolean;
  /** true num iPhone, iPad ou iPod. */
  isIOS: boolean;
  /** true num Android. */
  isAndroid: boolean;
  /** true num telemóvel ainda sem a app instalada. */
  canInstall: boolean;
}

/** Detecta se está em modo standalone (PWA instalada) */
function detectStandalone(): boolean {
  // iOS Safari
  if ("standalone" in window.navigator) {
    return !!(window.navigator as { standalone?: boolean }).standalone;
  }
  // Android Chrome / outros
  return window.matchMedia("(display-mode: standalone)").matches;
}

/**
 * Detecta se é mobile.
 *
 * O iPad entra aqui, mas não é o mesmo caso do iPhone: tem Fullscreen API e o
 * iPhone não. Quem decide se a avaliação arranca é o canStartExam, que junta
 * este ambiente à capacidade (hasFullscreenAPI) em vez de olhar só ao
 * dispositivo.
 */
function detectMobile(): boolean {
  return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(
    navigator.userAgent,
  );
}

/**
 * Lê o ambiente uma vez no primeiro render e volta a lê-lo sempre que o modo
 * de apresentação muda, para uma instalação a meio da sessão ser notada.
 */
export function usePWA(): PWAInfo {
  const [info, setInfo] = useState<PWAInfo>(() => {
    const isMobile = detectMobile();
    const isStandalone = detectStandalone();
    const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent);
    const isAndroid = /Android/.test(navigator.userAgent);

    let environment: PWAEnvironment;
    if (!isMobile) {
      environment = "desktop";
    } else if (isStandalone) {
      environment = "mobile-pwa";
    } else {
      environment = "mobile-browser";
    }

    return {
      environment,
      isMobile,
      isStandalone,
      isIOS,
      isAndroid,
      canInstall: isMobile && !isStandalone,
    };
  });

  // Escutar mudança de display-mode (instalação durante a sessão)
  useEffect(() => {
    const mq = window.matchMedia("(display-mode: standalone)");
    const handler = (e: MediaQueryListEvent) => {
      if (e.matches) {
        setInfo((prev) => ({
          ...prev,
          isStandalone: true,
          environment: prev.isMobile ? "mobile-pwa" : "desktop",
          canInstall: false,
        }));
      }
    };
    mq.addEventListener("change", handler);
    return () => mq.removeEventListener("change", handler);
  }, []);

  return info;
}

/**
 * O browser sabe pôr um elemento em ecrã inteiro?
 *
 * No Safari do iPhone a Fullscreen API não existe para elementos comuns, com
 * ou sem a app instalada (existe no iPad e no desktop). Sem ela, o
 * useAssessmentGuard não pede ecrã inteiro nem regista a detecção de saída:
 * metade das protecções não corre.
 */
export function hasFullscreenAPI(): boolean {
  return (
    typeof document !== "undefined" &&
    !!document.documentElement.requestFullscreen
  );
}

/**
 * Verifica se o exame pode ser iniciado neste ambiente.
 * Desktop: sempre pode.
 * Mobile PWA: pode, se o browser tiver ecrã inteiro — no iPhone não tem.
 * Mobile browser: não pode.
 */
export function canStartExam(env: PWAEnvironment): boolean {
  if (!hasFullscreenAPI()) return false;
  return env === "desktop" || env === "mobile-pwa";
}
