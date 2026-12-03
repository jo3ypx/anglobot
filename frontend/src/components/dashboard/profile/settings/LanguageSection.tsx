/**
 * src/components/dashboard/profile/settings/LanguageSection.tsx
 *
 * Uma secção de língua das definições do perfil: menu com as línguas que
 * lhe forem passadas. A escolha grava-se de imediato.
 *
 * É usada duas vezes, com listas e títulos diferentes: a língua da interface
 * (as quatro, inglês incluído) e a língua materna (as três, sem inglês).
 */
import React from "react";
import { Check, ChevronDown, Globe, Loader2 } from "lucide-react";
import { SettingsSection } from "./SettingsSection";
import { FlagIcon } from "../../../common/FlagIcon";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import { type NativeLanguage } from "../../../../context/OnboardingContext";
import { LANGUAGE_META, ENGLISH_META_BY_VARIANT, UI_LANGUAGE_IDS } from "../../../../lib/languageMeta";
import type { UseLanguageSettingsReturn } from "../../../../hooks/dashboard/profile/settings/useLanguageSettings";

/** Props da `LanguageSection`. */
interface LanguageSectionProps {
  /** Estado e acções da escolha da língua (`useLanguageSettings`). */
  settings: UseLanguageSettingsReturn;
  /** Variante activa; decide a bandeira e o nome do inglês (UK ou US). */
  activeVariant: "UK" | "US";
  /** Chave de tradução do título da secção. */
  titleKey: string;
  /** Línguas do menu, pela ordem em que aparecem. */
  languageIds?: NativeLanguage[];
  /** Linha de ajuda por baixo do menu; sem ela, não aparece nada. */
  hintKey?: string;
}

/**
 * Desenha o botão com a língua actual e, aberto, o menu de todas as línguas.
 * A opção escolhida fica marcada com um visto e grava-se logo.
 */
export const LanguageSection: React.FC<LanguageSectionProps> = ({
  settings,
  activeVariant,
  titleKey,
  languageIds = UI_LANGUAGE_IDS,
  hintKey,
}) => {
  const { t } = useTranslation();
  const {
    selectedLang,
    isDropdownOpen,
    dropdownRef,
    setIsDropdownOpen,
    isSavingLanguage,
    languageSaved,
    handleSelectLanguage,
  } = settings;

  /** Bandeira e nome da língua actual; no inglês, os da variante activa. */
  const currentLangMeta =
    selectedLang === "en"
      ? { ...LANGUAGE_META.en, ...ENGLISH_META_BY_VARIANT[activeVariant] }
      : LANGUAGE_META[selectedLang];

  return (
    <SettingsSection
      icon={<Globe size={16} className="text-indigo-300" />}
      title={t(titleKey)}
      hint={hintKey ? t(hintKey) : undefined}
      saved={languageSaved}
    >
      <div className="relative" ref={dropdownRef}>
        <button
          onClick={() => setIsDropdownOpen(!isDropdownOpen)}
          disabled={isSavingLanguage}
          className={`w-full flex items-center justify-between p-5 bg-white/5 border rounded-2xl transition-all disabled:opacity-60 ${
            isDropdownOpen
              ? "border-indigo-500 ring-4 ring-indigo-500/10"
              : "border-white/40 hover:bg-white/10"
          }`}
        >
          <div className="flex items-center gap-4">
            <FlagIcon countryCode={currentLangMeta.countryCode} size={32} />
            <span className="font-bold text-white">
              {currentLangMeta.label}
            </span>
          </div>
          {isSavingLanguage ? (
            <Loader2 size={18} className="text-indigo-300 animate-spin" />
          ) : (
            <ChevronDown
              size={20}
              className={`text-white/80 transition-transform duration-300 ${isDropdownOpen ? "rotate-180 text-indigo-300" : ""}`}
            />
          )}
        </button>
        {isDropdownOpen && (
          <div className="absolute top-full left-0 w-full mt-2 bg-[#2A2D3E] border border-white/10 rounded-2xl shadow-2xl overflow-hidden z-70 animate-in slide-in-from-top-2 duration-200">
            <div className="max-h-60 overflow-y-auto custom-scrollbar pr-4">
              {languageIds.map((langId) => {
                const meta =
                  langId === "en"
                    ? { ...LANGUAGE_META.en, ...ENGLISH_META_BY_VARIANT[activeVariant] }
                    : LANGUAGE_META[langId];
                const isSelected = selectedLang === langId;
                return (
                  <button
                    key={langId}
                    onClick={() => handleSelectLanguage(langId)}
                    className={`w-full flex items-center justify-between p-4 hover:bg-white/5 transition-colors ${isSelected ? "bg-indigo-500/10" : ""}`}
                  >
                    <div className="flex items-center gap-3">
                      <FlagIcon countryCode={meta.countryCode} size={24} />
                      <span
                        className={`font-bold ${isSelected ? "text-indigo-300" : "text-white/80"}`}
                      >
                        {meta.label}
                      </span>
                    </div>
                    {isSelected && (
                      <Check size={18} className="text-indigo-300" />
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </div>

    </SettingsSection>
  );
};
