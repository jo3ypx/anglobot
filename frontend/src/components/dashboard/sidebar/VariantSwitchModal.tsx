/**
 * src/components/dashboard/sidebar/VariantSwitchModal.tsx
 *
 * Modal de troca da variante do inglês (UK/US): confirmação e, na primeira
 * vez que se começa a variante, escolha da voz do bot. Recebe o estado de
 * `useVariantSwitch`. Os dois passos nunca estão no DOM ao mesmo tempo, por
 * isso partilham o id "variant-modal-title". Um pedido falhado deixa o passo
 * aberto com o aviso (`switchFailed`) e o botão a tentar de novo.
 *
 * Cada voz é uma linha com dois botões lado a lado — escolher (`aria-pressed`)
 * e ouvir a amostra —, nunca um botão dentro de outro.
 */

import React from "react";
import { Globe2, Check, Play, Square, Volume2 } from "lucide-react";
import { Modal } from "../../common/Modal";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import type { UseVariantSwitchReturn } from "../../../hooks/dashboard/sidebar/useVariantSwitch";
import { BOT_VOICES, botVoiceLabels } from "../../../lib/botVoices";

/** As partes de `useVariantSwitch` que este modal precisa de desenhar. */
type VariantSwitchModalProps = Pick<
  UseVariantSwitchReturn,
  | "modalStep"
  | "switchFailed"
  | "pendingVariant"
  | "selectedVoice"
  | "playingId"
  | "setSelectedVoice"
  | "applySwitch"
  | "playPreview"
  | "closeModal"
>;

/**
 * Modal de troca de variante, em dois passos: primeiro a confirmação da
 * mudança, depois a escolha da voz da variante nova, com amostras.
 */
export const VariantSwitchModal: React.FC<VariantSwitchModalProps> = ({
  modalStep,
  switchFailed,
  pendingVariant,
  selectedVoice,
  playingId,
  setSelectedVoice,
  applySwitch,
  playPreview,
  closeModal,
}) => {
  const { t } = useTranslation();

  const isBritish = pendingVariant === "UK";
  const voices = pendingVariant ? BOT_VOICES[pendingVariant] : [];
  const failedNotice = switchFailed ? (
    <p role="alert" className="text-sm font-bold text-red-300">
      {t("variantSwitchFailed")}
    </p>
  ) : null;

  return (
    <Modal
      isOpen={modalStep !== null}
      onClose={closeModal}
      loading={modalStep === "loading"}
      loadingTitle={isBritish ? t("switchingToBritish") : t("switchingToAmerican")}
      labelledBy="variant-modal-title"
    >
      {modalStep === "confirm" && (
        <div className="flex flex-col items-center text-center gap-6">
          <Globe2 size={48} className="text-indigo-300" />
          <h2
            id="variant-modal-title"
            className="brand-heading"
          >
            {isBritish ? t("switchToBritishTitle") : t("switchToAmericanTitle")}
          </h2>
          <p className="text-white/80 text-sm">{t("switchVariantBody")}</p>
          {failedNotice}
          <div className="flex w-full gap-4 mt-4">
            <button
              onClick={() => applySwitch()}
              className="min-h-11 min-w-11 modal-btn-primary"
            >
              {t("switch")}
            </button>
            <button
              onClick={closeModal}
              className="min-h-11 min-w-11 modal-btn-secondary"
            >
              {t("cancel")}
            </button>
          </div>
        </div>
      )}

      {modalStep === "voice" && (
        <div className="flex flex-col gap-6">
          <div className="text-center">
            <h2
              id="variant-modal-title"
              className="text-2xl font-black text-white uppercase italic tracking-tighter mb-2"
            >
              {isBritish ? t("chooseBritishVoiceTitle") : t("chooseAmericanVoiceTitle")}
            </h2>
            <p className="text-white/80 text-sm">
              {isBritish ? t("britishVoiceBody") : t("americanVoiceBody")}
            </p>
          </div>

          <div className="flex flex-col gap-3">
            {voices.map((voice) => {
              const isSelected = selectedVoice === voice.id;
              const isPlaying = playingId === voice.id;
              const labels = botVoiceLabels(voice, pendingVariant ?? "UK", t);
              return (
                <div
                  key={voice.id}
                  className={`flex items-center justify-between gap-3 p-4 rounded-2xl border transition-all ${
                    isSelected
                      ? "bg-indigo-500/10 border-indigo-500"
                      : "bg-white/3 border-white/40 hover:bg-white/6"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => setSelectedVoice(voice.id)}
                    aria-pressed={isSelected}
                    className="flex min-h-11 flex-1 items-center gap-4 text-left"
                  >
                    <div
                      className={`w-10 h-10 shrink-0 rounded-xl flex items-center justify-center transition-all ${
                        isSelected
                          ? "bg-indigo-700 text-white"
                          : "bg-white/5 text-white/80"
                      }`}
                    >
                      <Volume2
                        size={18}
                        aria-hidden="true"
                        className={
                          isPlaying ? "animate-pulse text-indigo-300" : ""
                        }
                      />
                    </div>
                    <div className="flex-1">
                      <span
                        className={`block font-black uppercase tracking-tight text-sm ${isSelected ? "text-white" : "text-gray-300"}`}
                      >
                        {labels.name}
                      </span>
                      <span className="text-xs font-black tracking-[0.3em] text-indigo-300 uppercase">
                        {labels.description}
                      </span>
                    </div>
                    <div
                      aria-hidden="true"
                      className={`w-5 h-5 shrink-0 rounded-full border-2 flex items-center justify-center transition-all ${
                        isSelected
                          ? "border-indigo-500 bg-indigo-500"
                          : "border-white/20"
                      }`}
                    >
                      {isSelected && (
                        <Check size={14} strokeWidth={3} className="text-white" />
                      )}
                    </div>
                  </button>
                  <button
                    type="button"
                    onClick={(e) => playPreview(voice.id, e)}
                    aria-label={`${isPlaying ? t("stopPreview") : t("playPreview")}: ${labels.name}`}
                    className={`min-h-11 min-w-11 shrink-0 rounded-full border flex items-center justify-center transition-all active:scale-95 ${
                      isPlaying
                        ? "bg-amber-500/20 border-amber-500 text-amber-200"
                        : "bg-white/5 border-white/40 text-white/80 hover:text-white"
                    }`}
                  >
                    {isPlaying ? (
                      <Square size={14} fill="currentColor" aria-hidden="true" />
                    ) : (
                      <Play size={14} fill="currentColor" className="ml-0.5" aria-hidden="true" />
                    )}
                  </button>
                </div>
              );
            })}
          </div>

          {failedNotice}
          <div className="flex w-full gap-4">
            <button
              onClick={() => applySwitch(selectedVoice)}
              disabled={!selectedVoice}
              className="min-h-11 min-w-11 modal-btn-primary disabled:bg-white/5 disabled:text-white/80 disabled:cursor-not-allowed"
            >
              {isBritish ? t("startBritishEnglish") : t("startAmericanEnglish")}
            </button>
            <button
              onClick={closeModal}
              className="min-h-11 min-w-11 modal-btn-secondary"
            >
              {t("cancel")}
            </button>
          </div>
        </div>
      )}
    </Modal>
  );
};
