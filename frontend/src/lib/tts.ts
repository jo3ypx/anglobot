// src/lib/tts.ts
//
// Leitura em voz alta: pede o áudio ao Piper através do backend (POST /api/tts/,
// autenticado) e, se falhar, usa a Web Speech API do browser. O texto é
// preparado por textForSpeech (sem emojis, rótulos nem formatação).

import type { ApiFetchOptions } from "./api";
import { textForSpeech } from "./speechText";
import { claimAudio, releaseAudio } from "./audioBus";

// Código de variante do id da voz → língua BCP-47 da Web Speech API.
const VARIANT_LANG: Record<string, string> = {
  US: "en-US",
  UK: "en-GB",
  CA: "en-CA",
  AU: "en-AU",
};

/** Língua da Web Speech API a partir do id da voz ("en-GB-female-1" → "en-GB"); en-US por omissão. */
function getLangFromVoiceId(voiceId: string): string {
  const parts = voiceId.split("-");
  const variant = parts[1]?.toUpperCase() ?? "US";
  return VARIANT_LANG[variant] ?? "en-US";
}

// ─── WEB SPEECH API (RESERVA) ─────────────────────────────────────────────────

/** Lê o texto com a voz do browser, quando o Piper falha. Sem Web Speech API, não faz nada. */
function speakFallback(
  text: string,
  voiceId: string,
  rate: number,
  onEnd?: () => void,
): void {
  if (!("speechSynthesis" in window)) return;

  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = getLangFromVoiceId(voiceId);
  utterance.rate = rate;
  if (onEnd) utterance.onend = onEnd;

  setTimeout(() => window.speechSynthesis.speak(utterance), 50);
}

// ─── PIPER (PRINCIPAL) ────────────────────────────────────────────────────────

// Áudio do Piper em reprodução, para o poder parar.
let currentAudio: HTMLAudioElement | null = null;

// Número da leitura activa. Cada `speak` toma um número no início e volta a
// compará-lo depois de cada espera; `stopSpeech` incrementa-o. O pedido ao
// Piper demora, e sem isto o áudio de uma leitura já mandada parar chegava
// depois do stop e começava a tocar sem nada que o parasse.
let generation = 0;

/** O que a leitura em voz alta pelo Piper precisa de receber. */
export interface SpeakOptions {
  /** Id da voz Piper (ex.: "en-GB-female-1"). */
  voiceId: string;
  /** Leitura lenta: velocidade de reprodução 0.75. */
  slow?: boolean;
  /** Chamada quando a leitura termina. */
  onEnd?: () => void;
  /** Pedido autenticado ao backend (o `authFetch` de `useAuthFetch`). */
  authFetch: (path: string, options?: ApiFetchOptions) => Promise<Response>;
}

/**
 * Lê `text` em voz alta, depois de parar a leitura anterior. O texto passa por
 * textForSpeech; se não sobrar nada para dizer, não lê. Se o pedido ao Piper ou
 * a reprodução falharem, usa a voz do browser.
 */
export async function speak(
  text: string,
  options: SpeakOptions,
): Promise<void> {
  const { voiceId, slow = false, onEnd, authFetch } = options;
  const rate = slow ? 0.75 : 1.0;

  stopSpeech();
  // O número desta leitura, tomado depois de o stopSpeech acima ter
  // incrementado o contador.
  const mine = generation;
  // A leitura em voz alta pára o que estiver a tocar (o clip de uma ficha, o
  // áudio de um exercício) e passa a ser o áudio activo (lib/audioBus.ts).
  claimAudio(stopSpeech);

  const cleanText = textForSpeech(text);
  if (!cleanText) return;

  try {
    const response = await authFetch("/api/tts/", {
      method: "POST",
      json: { text: cleanText, voice_id: voiceId, slow },
    });

    if (mine !== generation) return;

    if (!response.ok) {
      speakFallback(cleanText, voiceId, rate, onEnd);
      return;
    }

    const blob = await response.blob();
    if (mine !== generation) return;
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);

    audio.playbackRate = rate;

    audio.onended = () => {
      URL.revokeObjectURL(url);
      currentAudio = null;
      releaseAudio(stopSpeech);
      if (mine === generation) onEnd?.();
    };

    audio.onerror = () => {
      URL.revokeObjectURL(url);
      currentAudio = null;
      if (mine === generation) speakFallback(cleanText, voiceId, rate, onEnd);
    };

    currentAudio = audio;
    audio.play().catch(() => {
      if (mine === generation) speakFallback(cleanText, voiceId, rate, onEnd);
    });
  } catch {
    if (mine === generation) speakFallback(cleanText, voiceId, rate, onEnd);
  }
}

/** Pára a leitura em curso, do Piper ou da voz do browser. */
export function stopSpeech(): void {
  // Invalida a leitura em curso e qualquer pedido ao Piper ainda por chegar.
  generation += 1;
  releaseAudio(stopSpeech);
  if (currentAudio) {
    currentAudio.pause();
    currentAudio.src = "";
    currentAudio = null;
  }
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
}
