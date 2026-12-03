// src/components/chat/assessment/shared/ui/ExamAudioPlayer.tsx
//
// Leitor de áudio dos exercícios de Listening do exame e do Progress Check, com
// limite de reproduções por ficheiro. Só um leitor toca de cada vez: começar
// outro com um áudio a tocar pede confirmação. Se o ficheiro não carregar, o
// leitor é substituído por um aviso e não gasta reproduções.
//
// Os dois têm pastas de media diferentes: o exame em /exam-media/ e o Progress
// Check em /roadmap-media/progress-check/. `mediaPath` diz a qual das duas o
// `src` pertence.

import React, { useState, useRef, useCallback, useEffect, useId } from "react";
import { Play, VolumeX, Volume2, AlertTriangle } from "lucide-react";
import { API_BASE_URL, EXAM_MEDIA_PATH } from "../../../../../lib/api";
import {
  getActiveExamAudio,
  setActiveExamAudio,
  getAudioSwitchConfirmHandler,
} from "./examAudioSingleton";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";
import { claimAudio, releaseAudio } from "../../../../../lib/audioBus";
import { dismissNotice, showNotice } from "../../../../../lib/noticeStore";

/** Props do `ExamAudioPlayer`. */
interface ExamAudioPlayerProps {
  /** Caminho do ficheiro dentro de `mediaPath`. */
  src: string;
  /** Reproduções permitidas deste ficheiro; 2 por omissão. */
  playsAllowed?: number;
  // Reproduções já feitas deste ficheiro. Vem do fluxo
  // (hooks/chat/assessment/useAudioPlays.ts) para não voltar a 0 quando o
  // exercício é desmontado e montado de novo.
  playsUsed: number;
  /** Chamado no início de cada reprodução, para o fluxo contar mais uma. */
  onPlayStart: () => void;
  /** Pasta de media do `src`; por omissão a do exame (lib/api.ts). */
  mediaPath?: string;
}

/**
 * Desenha o botão de tocar, o contador de reproduções e o controlo de volume,
 * ou o aviso de áudio indisponível quando o ficheiro não carrega.
 */
export const ExamAudioPlayer: React.FC<ExamAudioPlayerProps> = ({
  src,
  playsAllowed = 2,
  playsUsed,
  onPlayStart,
  mediaPath = EXAM_MEDIA_PATH,
}) => {
  const { t } = useTranslation();
  /** O `<audio>` deste leitor. */
  const audioRef = useRef<HTMLAudioElement>(null);
  /** Este leitor está a tocar. */
  const [isPlaying, setIsPlaying] = useState(false);
  /** Volume entre 0 e 1, controlado pelo cursor. */
  const [volume, setVolume] = useState(1);
  /** O ficheiro não carregou — mostra o aviso em vez dos controlos. */
  const [failed, setFailed] = useState(false);

  /** Pára este leitor. É esta função que entra e sai do barramento de áudio. */
  const stopSelf = useCallback(() => {
    const audio = audioRef.current;
    if (audio) {
      audio.pause();
      audio.onended = null;
    }
    setIsPlaying(false);
  }, []);

  // Ao desmontar, deixa de ser o leitor activo (senão `isExamAudioPlaying`
  // ficaria true depois de sair do exercício).
  React.useEffect(() => {
    return () => {
      if (getActiveExamAudio()?.stop === stopSelf) {
        setActiveExamAudio(null);
      }
      releaseAudio(stopSelf);
    };
  }, [stopSelf]);

  const handlePlay = useCallback(() => {
    if (playsUsed >= playsAllowed || isPlaying) return;

    const startPlayback = () => {
      // Parar qualquer outro player activo antes de começar este
      const currentActive = getActiveExamAudio();
      if (currentActive && currentActive.stop !== stopSelf) {
        currentActive.stop();
      }
      setActiveExamAudio({ stop: stopSelf });
      // Também entra no barramento da app (lib/audioBus.ts): a leitura em voz
      // alta e os clips das fichas passam a parar este leitor e vice-versa.
      claimAudio(stopSelf);

      const audio = audioRef.current;
      if (!audio) return;
      audio.volume = volume;
      audio.currentTime = 0;
      setIsPlaying(true);
      // Regista a tentativa de imediato (persistente) — mesmo que o
      // utilizador saia do exercício a meio da reprodução, já conta.
      onPlayStart();

      audio.play();
      audio.onended = () => {
        const next = playsUsed + 2;
        if (next <= playsAllowed) {
          setTimeout(() => {
            audio.currentTime = 0;
            audio.play();
            audio.onended = () => {
              setIsPlaying(false);
              if (getActiveExamAudio()?.stop === stopSelf) setActiveExamAudio(null);
              releaseAudio(stopSelf);
            };
          }, 1500);
        } else {
          setIsPlaying(false);
          if (getActiveExamAudio()?.stop === stopSelf) setActiveExamAudio(null);
          releaseAudio(stopSelf);
        }
      };
    };

    // Já há outro leitor a tocar: pede confirmação antes de trocar.
    const activeAudio = getActiveExamAudio();
    const switchConfirm = getAudioSwitchConfirmHandler();
    if (activeAudio && activeAudio.stop !== stopSelf && switchConfirm) {
      switchConfirm(startPlayback);
      return;
    }

    startPlayback();
  }, [playsUsed, playsAllowed, isPlaying, volume, stopSelf, onPlayStart]);

  const exhausted = playsUsed >= playsAllowed;
  const playsId = useId();

  // Ficheiro de áudio em falta ou inválido: aviso que não interrompe e, no
  // lugar do leitor, um botão desactivado com o motivo no nome acessível.
  const noticeId = `exam-audio-${src}`;
  useEffect(() => {
    if (failed) showNotice({ id: noticeId, messageKey: "audioUnavailableForQuestion" });
    return () => dismissNotice(noticeId);
  }, [failed, noticeId]);

  if (failed) {
    return (
      <div className="flex items-center gap-3 my-3 p-3 rounded-xl bg-black/20 border border-white/15 w-fit">
        <button
          type="button"
          disabled
          aria-label={t("audioUnavailableForQuestion")}
          title={t("audioUnavailableForQuestion")}
          className="flex h-11 w-11 items-center justify-center rounded-lg border border-amber-300/60 text-amber-300 cursor-not-allowed"
        >
          <AlertTriangle size={16} aria-hidden="true" />
        </button>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-3 my-3 p-3 rounded-xl bg-black/20 border border-white/10 w-fit">
      <audio
        ref={audioRef}
        src={`${API_BASE_URL}${mediaPath}/${src}`}
        preload="auto"
        onError={() => {
          setIsPlaying(false);
          setFailed(true);
          if (getActiveExamAudio()?.stop === stopSelf) setActiveExamAudio(null);
        }}
      />
      {/* Botão de reprodução, com a mesma cor dos botões de navegação do
          exame. */}
      <button
        type="button"
        onClick={handlePlay}
        disabled={exhausted || isPlaying}
        aria-describedby={playsId}
        className={`min-h-11 min-w-11 flex items-center gap-2 px-4 py-2 rounded-lg font-black text-xs uppercase tracking-widest transition-all active:scale-95 ${
          exhausted
            ? "bg-black/20 border border-white/40 text-white/80 cursor-not-allowed"
            : isPlaying
              ? "bg-indigo-500/60 text-white cursor-not-allowed animate-pulse"
              : "bg-indigo-700 hover:bg-indigo-800 text-white cursor-pointer"
        }`}
      >
        <Play size={14} aria-hidden="true" />
        {isPlaying ? t("audioPlaying") : exhausted ? t("audioPlayed") : t("audioPlay")}
      </button>
      {/* Quantas reproduções restam: visível como 1/2, lido por extenso. */}
      <span id={playsId} className="text-xs font-mono text-white/80">
        <span aria-hidden="true">
          {playsUsed}/{playsAllowed}
        </span>
        <span className="sr-only">
          {t("audioPlaysLeft").replace("{n}", String(Math.max(0, playsAllowed - playsUsed)))}
        </span>
      </span>
      <div className="flex items-center gap-2">
        <VolumeX size={12} className="text-white/80" aria-hidden="true" />
        <input
          type="range"
          min="0"
          max="1"
          step="0.05"
          value={volume}
          aria-label={t("audioVolume")}
          onChange={(e) => {
            const v = parseFloat(e.target.value);
            setVolume(v);
            if (audioRef.current) audioRef.current.volume = v;
          }}
          className="w-20 accent-indigo-500"
        />
        <Volume2 size={12} className="text-white/80" />
      </div>
    </div>
  );
};
