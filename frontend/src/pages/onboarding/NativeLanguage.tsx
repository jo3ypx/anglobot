/**
 * src/pages/onboarding/NativeLanguage.tsx
 *
 * O primeiro passo do onboarding: a língua nativa do aluno. A lista tem as
 * três línguas de ensino (pt-PT, pt-BR e es) e não o inglês, porque é esse
 * que se vai aprender.
 *
 * São duas escolhas e não uma: escolhida a língua nativa, um modal pergunta
 * se a interface passa a essa língua ou fica em inglês. A resposta viaja em
 * `useNativeUI` e é ela que decide o `ui_language` gravado na conta
 * (hooks/onboarding/useOnboardingCompletion.ts).
 */
import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Check } from "lucide-react";
import { Modal } from "../../components/common/Modal";
import { FlagIcon } from "../../components/common/FlagIcon";
import { EmphasisedValue } from "../../components/common/EmphasisedValue";
import {
  type NativeLanguage as NativeLanguageType,
} from "../../context/OnboardingContext";
import { LANGUAGE_META } from "../../lib/languageMeta";
import { useOnboarding } from "@/hooks/onboarding/useOnboarding";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { setOnboardingLanguage } from "../../i18n/language";

import { translations } from "../../i18n/translations";

/** As línguas nativas oferecidas, pela ordem em que aparecem no ecrã. */
const LANGUAGES: NativeLanguageType[] = ["pt-PT", "pt-BR", "es"];

// Línguas do ecrã sem "en", usadas para indexar as chaves de tradução.
const NATIVE_LANGUAGES_AS_SUPPORTED: readonly ("pt-PT" | "pt-BR" | "es")[] = [
  "pt-PT", "pt-BR", "es",
];

/* ─── SAUDAÇÃO EM CADA LÍNGUA ──────────────────────────────────────────────── */
const WELCOME: Record<NativeLanguageType, string> = {
  "pt-PT": "Bem-vindo ao AngloBot!",
  "pt-BR": "Bem-vindo ao AngloBot!",
  es: "¡Bienvenido a AngloBot!",
  en: "Welcome to AngloBot!",
};

/* ─── LEGENDA DO TÍTULO EM VÁRIAS LÍNGUAS ────────────────────────────────────
   Esta página força a UI a inglês (ainda não se sabe que língua o
   utilizador fala) — por isso é a ÚNICA página do onboarding em que o
   texto de apoio ao título não pode vir de t() (que só devolve UMA
   língua de cada vez, a activa). Em vez disso, lê directamente da
   chave canónica "chooseNativeLanguage" (native_language.ts) para
   cada uma das línguas nativas suportadas, e mostra-as todas juntas —
   quem estiver a ler isto ainda não escolheu língua, por isso tem de
   perceber em qualquer uma das línguas suportadas.

   A linha lê a chave canónica em vez de texto à parte, por isso nunca diverge
   da tradução oficial. Só as 3 línguas nativas suportadas têm legenda. */
const SUBTITLE_LINE = Array.from(
  new Set(
    NATIVE_LANGUAGES_AS_SUPPORTED.map((lang) => translations.chooseNativeLanguage[lang]),
  ),
).join(" · ");

/** O primeiro passo do onboarding: a escolha da língua nativa. */
const NativeLanguage: React.FC = () => {
  const navigate = useNavigate();
  const { setNativeLanguage } = useOnboarding();
  const { t } = useTranslation();

  const [selected, setSelected] = useState<NativeLanguageType | null>(null);
  const [showUIModal, setShowUIModal] = useState(false);

  // Forçar inglês nesta página — o utilizador ainda não escolheu a língua.
  // O GlobalBackBlocker trata do bloqueio do back button.
  useEffect(() => {
    setOnboardingLanguage("en");
  }, []);

  const handleSelect = (lang: NativeLanguageType) => {
    setSelected(lang);
    setShowUIModal(true);
  };

  const handleUIChoice = (useNative: boolean) => {
    if (!selected) return;
    setNativeLanguage(selected, useNative);
    setShowUIModal(false);
    navigate("/onboarding/avatar-name", { replace: true });
  };

  const selectedMeta = selected ? LANGUAGE_META[selected] : null;

  return (
    <>
      {/* UI Language choice modal */}
      <Modal
        isOpen={showUIModal}
        onClose={() => setShowUIModal(false)}
        labelledBy="native-lang-modal-title"
      >
        <div className="centered-block-lg">
          {/* Header matches the Welcome Modal pattern: circular badge
              container with a border and tinted background, holding the
              icon/flag — kept consistent across onboarding modals. */}
          <div className="w-16 h-16 bg-indigo-500/20 rounded-[2rem] flex items-center justify-center border border-indigo-500/30 overflow-hidden">
            {selectedMeta && (
              <FlagIcon countryCode={selectedMeta.countryCode} size={32} />
            )}
          </div>
          <h2
            id="native-lang-modal-title"
            className="section-title"
          >
            {t("languagePreference")}
          </h2>
          <p className="muted-hint-text">
            {t("languagePreferenceBody")}{" "}
            <EmphasisedValue>{selectedMeta?.label}</EmphasisedValue>?
          </p>
          <div className="flex flex-col w-full gap-3 mt-2">
            <button
              onClick={() => handleUIChoice(false)}
              className="min-h-11 min-w-11 cta-btn-primary"
            >
              {t("keepEnglish")}
            </button>
            <button
              onClick={() => handleUIChoice(true)}
              className="min-h-11 min-w-11 cta-btn-secondary"
            >
              {t("switchTo")} {selectedMeta?.label}
            </button>
          </div>
        </div>
      </Modal>

      <div className="flex flex-col items-center justify-center min-h-[60vh] w-full py-8 px-4">
        {/* Título do passo (classe .onboarding-title). */}
        <div className="text-center mb-16 animate-in fade-in slide-in-from-top-4 duration-700">
          <h1 className="onboarding-title">
            {t("chooseNativeLanguage")}
          </h1>
          <h2 className="onboarding-subtitle">
            {SUBTITLE_LINE}
          </h2>
        </div>

        {/* Section heading for screen readers — keeps heading hierarchy
            sequential (h1 → h2 → h3) without changing the visual design */}
        <h2 className="sr-only">{t("availableNativeLanguagesHeading")}</h2>

        {/* Language cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 w-full max-w-4xl animate-in fade-in zoom-in duration-700">
          {LANGUAGES.map((lang) => {
            const meta = LANGUAGE_META[lang];
            const isSelected = selected === lang;
            return (
              <button
                key={lang}
                onClick={() => handleSelect(lang)}
                aria-pressed={isSelected}
                className={`min-h-11 min-w-11 group relative p-8 backdrop-blur-md border rounded-[2.5rem] transition-all duration-300 flex flex-col items-center gap-3 active:scale-[0.98] ${
                  isSelected
                    ? "bg-indigo-500/10 border-indigo-500"
                    : "bg-white/[0.03] border-white/40 hover:bg-indigo-500/10 hover:border-indigo-500/30"
                }`}
              >
                <FlagIcon
                  countryCode={meta.countryCode}
                  size={56}
                  className="mb-1 group-hover:scale-110 transition-transform duration-300"
                />
                <div className="text-center">
                  <h3 className="text-2xl font-black italic text-white uppercase tracking-tight">
                    {meta.label}
                  </h3>
                  <p className="text-sm text-indigo-200 font-medium italic mt-1">
                    {WELCOME[lang]}
                  </p>
                </div>
                {isSelected && (
                  <div
                    className="absolute top-4 right-4 w-8 h-8 bg-indigo-500 rounded-full flex items-center justify-center"
                    aria-hidden="true"
                  >
                    <Check size={16} className="text-white" />
                  </div>
                )}
                <div className="absolute inset-0 rounded-[2.5rem] bg-indigo-500/5 opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none" />
              </button>
            );
          })}
        </div>
      </div>
    </>
  );
};

export default NativeLanguage;
