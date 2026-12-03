/**
 * src/pages/onboarding/EnglishVariant.tsx
 *
 * Passo do onboarding para escolher a variante do inglês a aprender
 * (americano ou britânico).
 */
import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ChevronLeft, Check } from "lucide-react";
import {
  type EnglishVariant as EnglishVariantType,
} from "../../context/OnboardingContext";
import { useOnboarding } from "@/hooks/onboarding/useOnboarding";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { FlagIcon } from "../../components/common/FlagIcon";

/**
 * Variantes do inglês: id, chave de tradução do nome, chave da legenda e
 * código de país da bandeira.
 *
 * A bandeira vem do `<FlagIcon />` e não de um emoji: o Windows desenha os
 * emojis de bandeira como duas letras soltas, e este ecrã aparecia com «US» e
 * «GB» escritos em vez das bandeiras.
 */
const VARIANTS: {
  id: EnglishVariantType;
  nameKey: string;
  captionKey: string;
  countryCode: string;
}[] = [
  {
    id: "US",
    nameKey: "americanEnglishName",
    captionKey: "americanEnglishCaption",
    countryCode: "us",
  },
  {
    id: "UK",
    nameKey: "britishEnglishName",
    captionKey: "britishEnglishCaption",
    countryCode: "gb",
  },
];

/** O passo da escolha da variante de inglês a aprender. */
const EnglishVariant: React.FC = () => {
  const navigate = useNavigate();
  const { setVariant, resetStep } = useOnboarding();
  const { t } = useTranslation();
  const [selected, setSelected] = useState<EnglishVariantType | null>(null);

  const handleContinue = () => {
    if (!selected) return;
    setVariant(selected);
    navigate("/onboarding/voice-selection", { replace: true });
  };

  return (
    <div className="variant-picker-row">
      <button
        onClick={() => {
          resetStep("avatar-name");
          navigate("/onboarding/avatar-name", { replace: true });
        }}
        aria-label={t("goBack")}
        className="min-h-11 min-w-11 onboarding-back-btn"
      >
        <ChevronLeft size={48} strokeWidth={1.5} aria-hidden="true" />
      </button>

      <div className="onboarding-content-block">
        <div className="text-center">
          <h1 className="onboarding-title">
            {t("chooseAccent")}
          </h1>
          <h2 className="onboarding-subtitle">
            {t("selectVariant")}
          </h2>
        </div>

        <div className="grid grid-cols-1 gap-4">
          {VARIANTS.map((v) => (
            <button
              key={v.id}
              onClick={() => setSelected(v.id)}
              aria-pressed={selected === v.id}
              className={`min-h-11 min-w-11 group flex items-center justify-between p-8 rounded-[2.5rem] border transition-all duration-500 ${
                selected === v.id
                  ? "bg-indigo-500/10 border-indigo-500 shadow-[0_0_40px_rgba(99,102,241,0.1)] scale-[1.02]"
                  : "bg-white/[0.03] border-white/40 hover:bg-white/[0.06] hover:border-white/40 backdrop-blur-md"
              }`}
            >
              <div className="flex items-center gap-8">
                <div
                  className={`w-20 h-20 rounded-[1.8rem] flex items-center justify-center transition-all duration-500 shadow-inner text-5xl ${
                    selected === v.id
                      ? "bg-indigo-700 shadow-indigo-500/20"
                      : "bg-white/5"
                  }`}
                  aria-hidden="true"
                >
                  <FlagIcon countryCode={v.countryCode} size={48} />
                </div>
                <div className="text-left">
                  <span
                    className={`block text-2xl font-black italic uppercase tracking-tight transition-colors ${
                      selected === v.id ? "text-white" : "text-white/80"
                    }`}
                  >
                    {t(v.nameKey)}
                  </span>
                  <span className="text-xs font-black tracking-[0.3em] text-indigo-200 uppercase italic">
                    {t(v.captionKey)}
                  </span>
                </div>
              </div>
              <div
                className={`w-10 h-10 rounded-full border-2 flex items-center justify-center transition-all duration-500 ${
                  selected === v.id
                    ? "border-indigo-500 bg-indigo-500 shadow-lg"
                    : "border-white/10 bg-transparent"
                }`}
                aria-hidden="true"
              >
                {selected === v.id && (
                  <Check size={24} className="text-white" />
                )}
              </div>
            </button>
          ))}

          <button
            onClick={handleContinue}
            disabled={!selected}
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

export default EnglishVariant;
