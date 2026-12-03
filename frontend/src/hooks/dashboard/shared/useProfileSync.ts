/**
 * src/hooks/dashboard/shared/useProfileSync.ts
 *
 * Avisos entre partes da app que não partilham estado, por eventos do window:
 * perfil actualizado (nome, avatar), nível alterado, unidade concluída e
 * variante trocada. Quem muda o dado chama `notify…`; quem o mostra
 * subscreve com o hook `use…` correspondente, que chama sempre a versão mais
 * recente do callback.
 */
import { useEffect, useRef } from "react";
import { invalidateProfile } from "../../../lib/profileCache";

/** Nome do evento de perfil actualizado. */
export const PROFILE_UPDATED_EVENT = "anglobot:profile-updated";
/** Nome do evento de nível alterado. */
export const LEVEL_UPDATED_EVENT = "anglobot:level-updated";

/** O que mudou no perfil; só vêm os campos alterados. */
export interface ProfileUpdatePayload {
  /** Primeiro nome novo. */
  first_name?: string;
  /** Apelido novo. */
  last_name?: string;
  /** Username novo. */
  username?: string;
  /** URL da fotografia nova; null quando ela foi removida. */
  avatar?: string | null;
  /** Nível novo. */
  level?: string;
}

/** O nível antes e depois da alteração. */
export interface LevelUpdatePayload {
  /** O nível que passa a valer. */
  newLevel: string;
  /** O nível que valia antes. */
  previousLevel: string;
}

/** Emite o evento de actualização de perfil — chamar após PATCH /api/auth/me/ */
export function notifyProfileUpdated(payload: ProfileUpdatePayload): void {
  // O que este aviso anuncia mudou no servidor: a janela do
  // lib/profileCache.ts deixa de valer.
  invalidateProfile();
  window.dispatchEvent(
    new CustomEvent<ProfileUpdatePayload>(PROFILE_UPDATED_EVENT, {
      detail: payload,
    }),
  );
}

/** Emite o evento de actualização de nível — chamar após exame completado com sucesso */
export function notifyLevelUpdated(payload: LevelUpdatePayload): void {
  // O que este aviso anuncia mudou no servidor: a janela do
  // lib/profileCache.ts deixa de valer.
  invalidateProfile();
  window.dispatchEvent(
    new CustomEvent<LevelUpdatePayload>(LEVEL_UPDATED_EVENT, {
      detail: payload,
    }),
  );
}

/* ─── UNIT COMPLETED EVENT ───────────────────────────────────────────────────── */

/** Nome do evento de unidade concluída. */
export const UNIT_COMPLETED_EVENT = "anglobot:unit-completed";

/** Qual a unidade concluída e qual a que se segue. */
export interface UnitCompletedPayload {
  /** A unidade que acabou de ser concluída. */
  unitId: string;
  /** A unidade seguinte; ausente quando não há mais nenhuma. */
  nextUnitId?: string;
}

/** Emite o evento de unidade concluída */
export function notifyUnitCompleted(payload: UnitCompletedPayload): void {
  window.dispatchEvent(
    new CustomEvent<UnitCompletedPayload>(UNIT_COMPLETED_EVENT, {
      detail: payload,
    }),
  );
}

/** Subscreve conclusões de unidade */
export function useUnitCompleted(
  callback: (payload: UnitCompletedPayload) => void,
): void {
  const callbackRef = useRef(callback);
  useEffect(() => {
    callbackRef.current = callback;
  });
  useEffect(() => {
    const handler = (e: Event) => {
      callbackRef.current((e as CustomEvent<UnitCompletedPayload>).detail);
    };
    window.addEventListener(UNIT_COMPLETED_EVENT, handler);
    return () => window.removeEventListener(UNIT_COMPLETED_EVENT, handler);
  }, []);
}

/** Subscreve actualizações de nível */
export function useLevelUpdated(
  callback: (payload: LevelUpdatePayload) => void,
): void {
  const callbackRef = useRef(callback);
  useEffect(() => {
    callbackRef.current = callback;
  });
  useEffect(() => {
    const handler = (e: Event) => {
      callbackRef.current((e as CustomEvent<LevelUpdatePayload>).detail);
    };
    window.addEventListener(LEVEL_UPDATED_EVENT, handler);
    return () => window.removeEventListener(LEVEL_UPDATED_EVENT, handler);
  }, []);
}

/* ─── VARIANT CHANGED EVENT ──────────────────────────────────────────────────── */
// Evento de troca de variante (UK/US): o roadmap só é carregado no mount
// (useRoadmap.ts), por isso sem este aviso o dashboard (Lessons.tsx) só
// acompanharia a troca depois de um refresh. Mesmo padrão de
// LEVEL_UPDATED_EVENT e UNIT_COMPLETED_EVENT.

/** Nome do evento de troca de variante. */
export const VARIANT_CHANGED_EVENT = "anglobot:variant-changed";

/** A variante que passa a estar activa. */
export interface VariantChangedPayload {
  /** A variante nova. */
  variant: "UK" | "US";
}

/** Emite o evento de troca de variante — chamar depois de PATCH /api/auth/me/ com sucesso */
export function notifyVariantChanged(payload: VariantChangedPayload): void {
  // O que este aviso anuncia mudou no servidor: a janela do
  // lib/profileCache.ts deixa de valer.
  invalidateProfile();
  window.dispatchEvent(
    new CustomEvent<VariantChangedPayload>(VARIANT_CHANGED_EVENT, {
      detail: payload,
    }),
  );
}

/** Subscreve trocas de variante — usar em useRoadmap.ts e outros consumidores */
export function useVariantChanged(
  callback: (payload: VariantChangedPayload) => void,
): void {
  const callbackRef = useRef(callback);
  useEffect(() => {
    callbackRef.current = callback;
  });
  useEffect(() => {
    const handler = (e: Event) => {
      callbackRef.current((e as CustomEvent<VariantChangedPayload>).detail);
    };
    window.addEventListener(VARIANT_CHANGED_EVENT, handler);
    return () => window.removeEventListener(VARIANT_CHANGED_EVENT, handler);
  }, []);
}

/** Subscreve actualizações de perfil — usar na Sidebar ou outros componentes */
export function useProfileUpdated(
  callback: (payload: ProfileUpdatePayload) => void,
): void {
  // Guardar o callback num ref para que o handler registado no addEventListener
  // use sempre a versão mais recente, sem precisar de re-registar o listener.
  const callbackRef = useRef(callback);

  useEffect(() => {
    callbackRef.current = callback;
  });

  useEffect(() => {
    const handler = (e: Event) => {
      const detail = (e as CustomEvent<ProfileUpdatePayload>).detail;
      callbackRef.current(detail);
    };
    window.addEventListener(PROFILE_UPDATED_EVENT, handler);
    return () => window.removeEventListener(PROFILE_UPDATED_EVENT, handler);
  }, []); // registar apenas uma vez — o ref garante sempre o callback actual
}
