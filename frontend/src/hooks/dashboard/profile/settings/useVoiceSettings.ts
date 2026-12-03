/**
 * src/hooks/dashboard/profile/settings/useVoiceSettings.ts
 *
 * Secção "Voz do bot" das definições do perfil: amostra de cada voz
 * (`POST /api/tts/`) e gravação imediata da voz escolhida para a variante
 * activa (`PATCH /api/progress/update/`).
 */
import { useState, useRef, useCallback, type Dispatch, type SetStateAction } from "react";
import { useAuthFetch } from "../../../auth/useAuthFetch";
import { claimAudio, releaseAudio } from "../../../../lib/audioBus";

/** As amostras das vozes e a gravação da voz escolhida. */
export interface UseVoiceSettingsReturn {
  /** Voz cuja amostra está a tocar, ou null. */
  previewingVoice: string | null;
  /** O elemento de áudio da amostra em curso; null quando nenhuma toca. */
  previewAudioRef: React.RefObject<HTMLAudioElement | null>;
  /** true enquanto a gravação está a decorrer. */
  isSavingVoice: boolean;
  /** true depois de gravar; abre o alerta de sucesso até ser fechado. */
  voiceSaved: boolean;
  /** Escreve o estado de gravado, usado para fechar o alerta. */
  setVoiceSaved: Dispatch<SetStateAction<boolean>>;
  /** true depois de uma falha a gravar; abre o alerta de erro até ser fechado. */
  voiceSaveFailed: boolean;
  /** Escreve o estado de falha, usado para fechar o alerta. */
  setVoiceSaveFailed: Dispatch<SetStateAction<boolean>>;
  /** Toca a amostra de uma voz, ou pára-a se for a que já está a tocar. */
  handleVoicePreview: (voiceId: string, e: React.MouseEvent) => Promise<void>;
  /** Grava a voz escolhida para a variante activa. */
  handleSelectVoice: (voiceId: string) => Promise<void>;
}

/**
 * Reúne as amostras das vozes e a gravação da voz do bot.
 *
 * @param activeVariant Variante para a qual a voz é gravada.
 * @param currentVoice Voz gravada, mostrada como escolhida.
 * @param setCurrentVoice Escreve a voz em mostra depois de gravar.
 */
export function useVoiceSettings(
  activeVariant: "UK" | "US",
  currentVoice: string,
  setCurrentVoice: (v: string) => void,
): UseVoiceSettingsReturn {
  const authFetch = useAuthFetch();

  const [previewingVoice, setPreviewingVoice] = useState<string | null>(null);
  const [isSavingVoice, setIsSavingVoice] = useState(false);
  const [voiceSaved, setVoiceSaved] = useState(false);
  const [voiceSaveFailed, setVoiceSaveFailed] = useState(false);
  const previewAudioRef = useRef<HTMLAudioElement | null>(null);

  /**
   * Toca a amostra de uma voz. Se já houver uma amostra a tocar, pára-a;
   * clicar na mesma voz só pára. Os handlers do áudio anterior são
   * desligados antes de limpar o `src`, porque limpar o `src` dispara um
   * evento `error` que, de outra forma, marcaria a nova voz como parada.
   */
  const handleVoicePreview = async (voiceId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (previewAudioRef.current) {
      previewAudioRef.current.onended = null;
      previewAudioRef.current.onerror = null;
      previewAudioRef.current.pause();
      previewAudioRef.current.src = "";
      const wasSameVoice = previewingVoice === voiceId;
      previewAudioRef.current = null;
      if (wasSameVoice) {
        setPreviewingVoice(null);
        return;
      }
    }
    setPreviewingVoice(voiceId);
    try {
      const res = await authFetch("/api/tts/", {
        method: "POST",
        json: {
          text: "Hello! I am AngloBot, your English companion.",
          voice_id: voiceId,
        },
      });
      if (!res.ok) throw new Error();
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      previewAudioRef.current = audio;
      // A amostra também entra no barramento (lib/audioBus.ts).
      const stop = () => audio.pause();
      audio.onended = () => {
        releaseAudio(stop);
        setPreviewingVoice(null);
        URL.revokeObjectURL(url);
      };
      audio.onerror = () => {
        releaseAudio(stop);
        setPreviewingVoice(null);
        URL.revokeObjectURL(url);
      };
      audio.onpause = () => setPreviewingVoice(null);
      claimAudio(stop);
      audio.play().catch(() => setPreviewingVoice(null));
    } catch {
      setPreviewingVoice(null);
    }
  };

  /**
   * Grava a voz escolhida, se for diferente da actual. Com sucesso, actualiza
   * a voz actual e abre o alerta de sucesso. Se o pedido falhar, a voz não
   * muda e abre o alerta de erro.
   */
  const handleSelectVoice = useCallback(
    async (voiceId: string) => {
      if (voiceId === currentVoice) return;
      setIsSavingVoice(true);
      try {
        const res = await authFetch("/api/progress/update/", {
          method: "PATCH",
          json: { variant: activeVariant, bot_voice: voiceId },
        });
        if (!res.ok) throw new Error("Failed to save voice");
        setCurrentVoice(voiceId);
        setVoiceSaved(true);
      } catch {
        setVoiceSaveFailed(true);
      } finally {
        setIsSavingVoice(false);
      }
    },
    [currentVoice, activeVariant, setCurrentVoice, authFetch],
  );

  return {
    previewingVoice,
    previewAudioRef,
    isSavingVoice,
    voiceSaved,
    setVoiceSaved,
    voiceSaveFailed,
    setVoiceSaveFailed,
    handleVoicePreview,
    handleSelectVoice,
  };
}
