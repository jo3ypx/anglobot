/**
 * src/pages/onboarding/VoiceSelection.tsx
 *
 * Passo do onboarding para escolher a voz do bot da variante escolhida, com
 * amostra de cada voz (/api/tts/).
 */
import React, { useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { ChevronLeft, Check, Volume2, Play, Square } from "lucide-react";
import {
  type EnglishVariant,
} from "../../context/OnboardingContext";
import { useOnboarding } from "@/hooks/onboarding/useOnboarding";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { useAuthFetch } from "../../hooks/auth/useAuthFetch";
import { BOT_VOICES, botVoiceLabels, type BotVoice } from "../../lib/botVoices";

/** O passo da escolha da voz do bot, com amostra de cada uma. */
const VoiceSelection: React.FC = () => {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const authFetch = useAuthFetch();
  const { data, setBotVoice, resetStep } = useOnboarding();

  const variant: EnglishVariant = data.variant ?? "UK";
  const [selectedVoice, setSelectedVoice] = useState<string | null>(null);
  const [playingId, setPlayingId] = useState<string | null>(null);
  const currentAudioRef = useRef<HTMLAudioElement | null>(null);

  const availableVoices = BOT_VOICES[variant];

  const handlePlaySample = async (voice: BotVoice, e: React.MouseEvent) => {
    e.stopPropagation();
    if (currentAudioRef.current) {
      currentAudioRef.current.pause();
      currentAudioRef.current.src = "";
      currentAudioRef.current = null;
      if (playingId === voice.id) {
        setPlayingId(null);
        return;
      }
    }
    setPlayingId(voice.id);
    try {
      const res = await authFetch("/api/tts/", {
        method: "POST",
        json: {
          text: "Hi! I am AngloBot, and I will be your English companion. Together we will improve your language skills step by step.",
          voice_id: voice.id,
        },
      });
      if (!res.ok) throw new Error("TTS failed");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      currentAudioRef.current = audio;
      audio.onended = () => {
        setPlayingId(null);
        URL.revokeObjectURL(url);
        currentAudioRef.current = null;
      };
      audio.onerror = () => {
        setPlayingId(null);
        URL.revokeObjectURL(url);
        currentAudioRef.current = null;
      };
      audio.play().catch(() => setPlayingId(null));
    } catch {
      setPlayingId(null);
    }
  };

  const handleContinue = () => {
    if (!selectedVoice) return;
    if (currentAudioRef.current) {
      currentAudioRef.current.pause();
      currentAudioRef.current.src = "";
      currentAudioRef.current = null;
      setPlayingId(null);
    }
    setBotVoice(selectedVoice);
    navigate("/onboarding/interests", { replace: true });
  };

  const handleCardKeyDown = (
    e: React.KeyboardEvent<HTMLDivElement>,
    voiceId: string,
  ) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      setSelectedVoice(voiceId);
    }
  };

  return (
    <div className="variant-picker-row">
      <button
        onClick={() => {
          if (currentAudioRef.current) {
            currentAudioRef.current.pause();
            currentAudioRef.current.src = "";
            currentAudioRef.current = null;
            setPlayingId(null);
          }
          resetStep("english-variant");
          navigate("/onboarding/english-variant", { replace: true });
        }}
        aria-label={t("goBack")}
        className="min-h-11 min-w-11 onboarding-back-btn"
      >
        <ChevronLeft size={48} strokeWidth={1.5} aria-hidden="true" />
      </button>

      <div className="onboarding-content-block">
        <div className="text-center">
          <h1 className="onboarding-title">
            {t("chooseVoice")}
          </h1>
          <h2 className="onboarding-subtitle">
            {t("selectVoice")}
          </h2>
        </div>

        <div
          className="grid grid-cols-1 gap-4"
          role="radiogroup"
          aria-label={t("chooseVoice")}
        >
          {availableVoices.map((voice) => {
            const isSelected = selectedVoice === voice.id;
            const isPlaying = playingId === voice.id;
            const labels = botVoiceLabels(voice, variant, t);
            return (
              <div
                key={voice.id}
                role="radio"
                aria-checked={isSelected}
                tabIndex={0}
                onClick={() => setSelectedVoice(voice.id)}
                onKeyDown={(e) => handleCardKeyDown(e, voice.id)}
                className={`group flex items-center justify-between p-8 rounded-[2.5rem] border transition-all duration-500 w-full select-none cursor-pointer focus:outline-none focus-visible:ring-4 focus-visible:ring-indigo-500/40 ${
                  isSelected
                    ? "bg-indigo-500/10 border-indigo-500 shadow-[0_0_40px_rgba(99,102,241,0.1)] scale-[1.02]"
                    : "bg-white/[0.03] border-white/10 hover:bg-white/[0.06] hover:border-white/20 backdrop-blur-md"
                }`}
              >
                <div className="flex items-center gap-8">
                  <div
                    className={`w-20 h-20 rounded-[1.8rem] flex items-center justify-center transition-all duration-500 shadow-inner text-white/80 ${
                      isSelected
                        ? "bg-indigo-700 shadow-indigo-500/20 text-white"
                        : "bg-white/5"
                    }`}
                    aria-hidden="true"
                  >
                    <Volume2
                      size={36}
                      className={
                        isPlaying ? "animate-pulse text-indigo-300" : ""
                      }
                    />
                  </div>
                  <div className="text-left">
                    <span
                      className={`block text-2xl font-black italic uppercase tracking-tight transition-colors ${
                        isSelected ? "text-white" : "text-white/80"
                      }`}
                    >
                      {labels.name}
                    </span>
                    <span className="text-xs font-black tracking-[0.3em] text-indigo-200 uppercase italic">
                      {labels.description}
                    </span>
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <button
                    type="button"
                    onClick={(e) => handlePlaySample(voice, e)}
                    aria-label={isPlaying ? t("stopPreview") : t("playPreview")}
                    className={`w-12 h-12 rounded-full border flex items-center justify-center transition-all active:scale-95 ${
                      isPlaying
                        ? "bg-amber-500/20 border-amber-500 text-amber-200"
                        : "bg-white/5 border-white/40 text-white/80 hover:text-white group-hover:border-white/40"
                    }`}
                  >
                    {isPlaying ? (
                      <Square
                        size={16}
                        fill="currentColor"
                        aria-hidden="true"
                      />
                    ) : (
                      <Play
                        size={16}
                        fill="currentColor"
                        className="ml-0.5"
                        aria-hidden="true"
                      />
                    )}
                  </button>
                  <div
                    className={`w-10 h-10 rounded-full border-2 flex items-center justify-center transition-all duration-500 ${
                      isSelected
                        ? "border-indigo-500 bg-indigo-500 shadow-lg"
                        : "border-white/10 bg-transparent"
                    }`}
                    aria-hidden="true"
                  >
                    {isSelected && <Check size={24} className="text-white" />}
                  </div>
                </div>
              </div>
            );
          })}

          <button
            onClick={handleContinue}
            disabled={!selectedVoice}
            className="min-h-11 min-w-11 variant-confirm-btn"
          >
            {t("continueJourney")}
          </button>
        </div>
      </div>

      <div className="onboarding-back-btn-spacer" />
    </div>
  );
};

export default VoiceSelection;
