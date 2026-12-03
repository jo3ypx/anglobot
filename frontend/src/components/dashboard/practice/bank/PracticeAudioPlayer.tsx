/**
 * src/components/dashboard/practice/bank/PracticeAudioPlayer.tsx
 *
 * Leitor do áudio de um listening do banco do Practice. Antes da correcção
 * final o número de reproduções está limitado a `playsAllowed`; depois
 * (`unlimited`), o aluno ouve as vezes que quiser.
 *
 * O botão **0,75×** abranda o áudio (`playbackRate`), com
 * `aria-pressed`; a escolha fica para as reproduções seguintes deste leitor. O
 * leitor do PC e do exame (ExamAudioPlayer) não o tem: a velocidade faz parte
 * da prova.
 *
 * O cursor de volume é o mesmo do ExamAudioPlayer, com o mesmo nome acessível
 * (`audioVolume`): o aluno que o tem no exame tem de o ter na lição.
 */
import React, { useEffect, useRef, useState } from "react";
import { Pause, Play, Volume2, VolumeX } from "lucide-react";
import { useExclusiveAudio } from "../../../../lib/audioBus";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";

/** Props do `PracticeAudioPlayer`. */
interface PracticeAudioPlayerProps {
  /** URL completo do ficheiro de áudio. */
  src: string;
  /** Reproduções permitidas; ignorado com `unlimited`. */
  playsAllowed: number;
  /** Sem limite de reproduções. */
  unlimited: boolean;
  /** false esconde o rótulo "Sem limite" (leitores das lições, sempre livres). */
  showUnlimited?: boolean;
}

/** A velocidade lenta (a mesma da leitura em voz alta). */
export const SLOW_RATE = 0.75;

/**
 * Desenha o botão de tocar, o contador de reproduções e o botão de velocidade
 * lenta. Só um áudio toca na app de cada vez.
 */
export const PracticeAudioPlayer: React.FC<PracticeAudioPlayerProps> = ({
  src,
  playsAllowed,
  unlimited,
  showUnlimited = true,
}) => {
  const { t, lang } = useTranslation();
  /** O `<audio>` deste leitor. */
  const audioRef = useRef<HTMLAudioElement>(null);
  // Um só áudio a tocar na app (lib/audioBus.ts).
  const bus = useExclusiveAudio(audioRef);
  /** Reproduções já feitas neste leitor. */
  const [playsUsed, setPlaysUsed] = useState(0);
  /** Este leitor está a tocar. */
  const [playing, setPlaying] = useState(false);
  /** A velocidade lenta está ligada. */
  const [slow, setSlow] = useState(false);
  /** Volume entre 0 e 1, controlado pelo cursor. */
  const [volume, setVolume] = useState(1);

  // A velocidade escolhida vale também para o áudio que já está a tocar.
  useEffect(() => {
    if (audioRef.current) audioRef.current.playbackRate = slow ? SLOW_RATE : 1;
  }, [slow]);

  // O volume escolhido vale também para o áudio que já está a tocar.
  useEffect(() => {
    if (audioRef.current) audioRef.current.volume = volume;
  }, [volume]);

  useEffect(() => {
    const audio = audioRef.current;
    return () => audio?.pause();
  }, []);

  const exhausted = !unlimited && playsUsed >= playsAllowed;

  const toggle = () => {
    const audio = audioRef.current;
    if (!audio) return;
    if (playing) {
      audio.pause();
      return;
    }
    if (exhausted) return;
    setPlaysUsed((n) => n + 1);
    audio.currentTime = 0;
    void audio.play().catch(() => setPlaying(false));
  };

  return (
    <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-black/20 p-3">
      <button
        type="button"
        onClick={toggle}
        disabled={exhausted && !playing}
        className={`flex min-h-11 min-w-11 items-center gap-2 rounded-lg px-4 text-xs font-black uppercase tracking-widest transition-colors ${
          exhausted && !playing
            ? "cursor-not-allowed border border-white/40 bg-black/20 text-white/80"
            : "bg-indigo-700 text-white hover:bg-indigo-800"
        }`}
      >
        {playing ? <Pause size={14} aria-hidden="true" /> : <Play size={14} aria-hidden="true" />}
        {playing ? t("audioPlaying") : exhausted ? t("audioPlayed") : t("audioPlay")}
      </button>
      <button
        type="button"
        onClick={() => setSlow((value) => !value)}
        aria-pressed={slow}
        aria-label={t("audioSlowDown")}
        className={`flex min-h-11 min-w-11 items-center justify-center rounded-lg border px-3 text-xs font-black tabular-nums transition-colors ${
          slow ? "border-amber-300/60 bg-amber-500/20 text-amber-100" : "border-white/30 bg-white/5 text-white/90 hover:bg-white/10"
        }`}
      >
        {SLOW_RATE.toLocaleString(lang)}×
      </button>
      {/* "Sem limite" só quando informa (no Practice, depois da correcção, as
          reproduções deixam de contar); nas lições o leitor é sempre livre. */}
      {(!unlimited || showUnlimited) && (
        <span className="text-xs font-bold text-white/80">
          {unlimited ? t("practiceUnlimitedPlays") : `${playsUsed}/${playsAllowed}`}
        </span>
      )}
      <div className="flex items-center gap-2">
        <VolumeX size={12} className="text-white/80" aria-hidden="true" />
        <input
          type="range"
          min="0"
          max="1"
          step="0.05"
          value={volume}
          aria-label={t("audioVolume")}
          onChange={(event) => setVolume(parseFloat(event.target.value))}
          className="w-20 accent-indigo-500"
        />
        <Volume2 size={12} className="text-white/80" aria-hidden="true" />
      </div>
      <audio
        ref={audioRef}
        src={src}
        preload="auto"
        onPlay={() => {
          if (audioRef.current) {
            audioRef.current.playbackRate = slow ? SLOW_RATE : 1;
            audioRef.current.volume = volume;
          }
          bus.claim();
          setPlaying(true);
        }}
        onPause={() => {
          bus.release();
          setPlaying(false);
        }}
        onEnded={() => {
          bus.release();
          setPlaying(false);
        }}
      />
    </div>
  );
};
