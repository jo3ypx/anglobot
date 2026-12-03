/**
 * src/hooks/study/studyClockScope.ts
 *
 * Onde corre o relógio de estudo (components/study/StudyClock.tsx): as páginas
 * de estudo — os steps das lições, o Progress Check, o exame de nível, a aula
 * de exercícios e o free talk (`/practice/…`) e as páginas dos cartões do
 * Practice (`/dashboard/practice/<cartão>`) — e enquanto um componente o
 * segura (`useStudyClockHold`: o modal do conteúdo de um step no roadmap).
 * Fica de fora o placement, o roadmap, a grelha do Practice, o perfil e as
 * definições.
 */
import { useEffect, useSyncExternalStore } from "react";

/**
 * Prefixos das rotas em que o relógio conta. Todos acabam em "/", por isso a
 * grelha do Practice (`/dashboard/practice`, sem nada a seguir) fica de fora.
 */
const STUDY_PATH_PREFIXES = ["/lesson/", "/progress-check/", "/level-exam/", "/practice/", "/dashboard/practice/"];

/** Uma página de estudo? */
export function isStudyPath(pathname: string): boolean {
  return STUDY_PATH_PREFIXES.some((prefix) => pathname.startsWith(prefix));
}

/** Quantos componentes seguram o relógio neste momento. */
let holds = 0;
/** Quem quer ser avisado de cada mudança na contagem. */
const listeners = new Set<() => void>();
/** Regista um interessado e devolve a função que o retira. */
const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
};
/** O valor lido pelo useSyncExternalStore, no cliente e no servidor. */
const isHeld = () => holds > 0;

/** Segura o relógio a correr enquanto `active` for verdadeiro (fora das páginas de estudo). */
export function useStudyClockHold(active: boolean): void {
  useEffect(() => {
    if (!active) return;
    holds += 1;
    listeners.forEach((listener) => listener());
    return () => {
      holds -= 1;
      listeners.forEach((listener) => listener());
    };
  }, [active]);
}

/** Algum componente está a segurar o relógio? */
export function useStudyClockHeld(): boolean {
  return useSyncExternalStore(subscribe, isHeld, isHeld);
}
