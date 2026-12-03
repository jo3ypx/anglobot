/**
 * src/components/dashboard/profile/settings/VoiceSection.tsx
 *
 * Secção "Voz do bot" das definições do perfil: as quatro vozes da variante
 * activa, com botão de amostra. Clicar numa voz grava-a de imediato.
 */
import React from "react";
import { Check, Play, Square, Volume2 } from "lucide-react";
import { SettingsSection } from "./SettingsSection";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import type { UseVoiceSettingsReturn } from "../../../../hooks/dashboard/profile/settings/useVoiceSettings";
import { BOT_VOICES, botVoiceLabels } from "../../../../lib/botVoices";

/** Props da `VoiceSection`. */
interface VoiceSectionProps {
  /** Estado e acções da escolha da voz (`useVoiceSettings`). */
  settings: UseVoiceSettingsReturn;
  /** Variante activa; decide quais as quatro vozes oferecidas. */
  activeVariant: "UK" | "US";
  /** Voz gravada para a variante activa ("" quando nunca foi escolhida). */
  currentVoice: string;
}

/**
 * Desenha as vozes da variante activa, cada uma com o botão de ouvir uma
 * amostra; escolher uma grava-a logo.
 */
export const VoiceSection: React.FC<VoiceSectionProps> = ({
  settings,
  activeVariant,
  currentVoice,
}) => {
  const { t } = useTranslation();
  const {
    previewingVoice,
    isSavingVoice,
    voiceSaved,
    handleVoicePreview,
    handleSelectVoice,
  } = settings;

  // Quando a voz gravada não é nenhuma das quatro (por exemplo, "" numa conta
  // que nunca escolheu voz), a primeira da variante aparece como actual.
  const activeVoices = BOT_VOICES[activeVariant];
  const resolvedCurrentVoice = activeVoices.some(
    (v) => v.id === currentVoice,
  )
    ? currentVoice
    : activeVoices[0].id;

  return (
    <SettingsSection
      icon={<Volume2 size={16} className="text-indigo-300" />}
      title={`${t("botVoice")} (${activeVariant})`}
      hint={t("botVoiceHint")}
      saved={voiceSaved}
    >
      <div className="grid grid-cols-2 gap-2">
        {activeVoices.map((v) => {
          const isCurrent = v.id === resolvedCurrentVoice;
          const isPlaying = previewingVoice === v.id;
          const labels = botVoiceLabels(v, activeVariant, t);
          return (
            <div
              key={v.id}
              role="button"
              tabIndex={0}
              onClick={() =>
                !isSavingVoice && !isCurrent && handleSelectVoice(v.id)
              }
              onKeyDown={(e) => {
                if (
                  (e.key === "Enter" || e.key === " ") &&
                  !isSavingVoice &&
                  !isCurrent
                ) {
                  e.preventDefault();
                  handleSelectVoice(v.id);
                }
              }}
              className={`flex items-center justify-between px-4 py-3 rounded-2xl border transition-all ${
                isSavingVoice ? "opacity-60 pointer-events-none" : ""
              } ${
                isCurrent
                  ? "bg-indigo-500/10 border-indigo-500 cursor-default"
                  : "bg-white/5 border-white/10 hover:bg-white/10 cursor-pointer"
              }`}
            >
              <div className="flex flex-col items-start min-w-0">
                <span
                  className={`font-black text-xs truncate ${isCurrent ? "text-white" : "text-white/80"}`}
                >
                  {labels.name}
                </span>
                <span
                  className={`text-xs truncate ${isCurrent ? "text-indigo-300" : "text-white/80"}`}
                >
                  {labels.description}
                </span>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <button
                  type="button"
                  onClick={(e) => handleVoicePreview(v.id, e)}
                  aria-label={
                    isPlaying ? t("stopPreview") : t("playPreview")
                  }
                  className={`min-h-11 min-w-11 p-1.5 rounded-lg border transition-all ${
                    isPlaying
                      ? "bg-amber-500/20 border-amber-500/40 text-amber-200"
                      : "bg-white/5 border-white/40 text-white/80 hover:text-white"
                  }`}
                >
                  {isPlaying ? (
                    <Square size={12} fill="currentColor" />
                  ) : (
                    <Play
                      size={12}
                      fill="currentColor"
                      className="ml-0.5"
                    />
                  )}
                </button>
                <div
                  className={`w-5 h-5 rounded-full border-2 flex items-center justify-center shrink-0 ${
                    isCurrent
                      ? "border-indigo-500 bg-indigo-500"
                      : "border-white/20"
                  }`}
                >
                  {isCurrent && <Check size={14} strokeWidth={3} className="text-white" />}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </SettingsSection>
  );
};
