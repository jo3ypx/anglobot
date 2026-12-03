/**
 * src/hooks/study/useStudyClock.ts
 *
 * O relógio de estudo (a contagem em lib/studyClock.ts): liga-o às interacções
 * do aluno, ao áudio a tocar (lib/audioBus.ts:isAudioPlaying) e à visibilidade
 * da página, e envia o tempo confirmado ao servidor de 30 em 30 segundos
 * (POST /api/progress/study-ping/, com o fuso horário do browser — o dia da
 * sequência de dias é o dia local do aluno). Ao esconder ou fechar a página
 * envia o que falta, com `keepalive`. Um envio que falha fica para o seguinte.
 *
 * Só corre com `active` (as páginas de estudo, components/study/StudyClock.tsx).
 */
import { useEffect, useRef } from "react";
import { useAuthFetch } from "../auth/useAuthFetch";
import { isAudioPlaying } from "../../lib/audioBus";
import { StudyClock } from "../../lib/studyClock";

/** De quanto em quanto tempo o tempo confirmado vai para o servidor. */
export const STUDY_PING_INTERVAL_MS = 30_000;

/** Os eventos do browser que contam como o aluno estar a trabalhar na página. */
const INTERACTION_EVENTS = ["keydown", "pointerdown", "touchstart", "wheel", "scroll"] as const;

/** O fuso horário do browser; string vazia quando ele não o sabe dizer. */
function browserTimezone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone ?? "";
  } catch {
    return "";
  }
}

/**
 * Liga o relógio às interacções, ao áudio a tocar e à visibilidade da página,
 * e envia o tempo contado de 30 em 30 segundos e ao sair. Com `active` a
 * false não regista nada.
 */
export function useStudyClock(active: boolean): void {
  const authFetch = useAuthFetch();
  const clockRef = useRef(new StudyClock());

  useEffect(() => {
    if (!active) return;
    const clock = clockRef.current;
    const visible = () => document.visibilityState === "visible";

    const send = (keepalive = false) => {
      const seconds = clock.take();
      if (seconds <= 0) return;
      void authFetch("/api/progress/study-ping/", {
        method: "POST",
        json: { seconds, timezone: browserTimezone() },
        keepalive,
      })
        .then((res) => {
          if (!res.ok && res.status !== 400) clock.restore(seconds);
        })
        .catch(() => clock.restore(seconds));
    };

    const onInteraction = () => {
      if (visible()) clock.interact(Date.now());
    };
    const onHide = () => {
      clock.hide(Date.now());
      send(true);
    };
    const onVisibility = () => {
      if (visible()) clock.interact(Date.now());
      else onHide();
    };

    // Entrar numa página de estudo conta como começar a estudar.
    if (visible()) clock.interact(Date.now());
    INTERACTION_EVENTS.forEach((name) => window.addEventListener(name, onInteraction, { passive: true, capture: true }));
    document.addEventListener("visibilitychange", onVisibility);
    window.addEventListener("pagehide", onHide);
    const mediaTimer = window.setInterval(() => {
      if (visible() && isAudioPlaying()) clock.tickMedia(Date.now());
    }, 1000);
    const sendTimer = window.setInterval(() => send(), STUDY_PING_INTERVAL_MS);

    return () => {
      INTERACTION_EVENTS.forEach((name) => window.removeEventListener(name, onInteraction, { capture: true }));
      document.removeEventListener("visibilitychange", onVisibility);
      window.removeEventListener("pagehide", onHide);
      window.clearInterval(mediaTimer);
      window.clearInterval(sendTimer);
      // Sair da página de estudo confirma o tempo até aqui e envia-o.
      clock.hide(Date.now());
      send(true);
    };
  }, [active, authFetch]);
}
