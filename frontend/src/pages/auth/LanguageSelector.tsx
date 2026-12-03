// src/pages/auth/LanguageSelector.tsx
//
// Seletor da língua da interface antes de a conta ter uma. Controlado por quem
// o monta (value/onChange), que guarda a escolha no seu estado para o ecrã
// voltar a renderizar. A escolha fica em localStorage para sobreviver a um
// refresh e não é gravada na conta.
//
// Dois sítios o usam, pela mesma razão: as páginas de autenticação (AuthHome) e
// o modal de boas-vindas do onboarding (pages/onboarding/OnboardingLayout.tsx),
// que aparece antes do passo onde a língua é escolhida.
//
// Os dois aplicam a escolha com setProfileLanguage (e não setOnboardingLanguage,
// que tem prioridade sobre o perfil): depois do login, AuthContext substitui-a
// pela língua da conta.
import { useEffect, useRef, useState } from "react";
import { ChevronDown } from "lucide-react";
import { FlagIcon } from "../../components/common/FlagIcon";
import { LANGUAGE_META } from "../../lib/languageMeta";
import { type RawLanguageChoice } from "../../i18n/language";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { AUTH_LANG_STORAGE_KEY, AUTH_LANGUAGE_OPTIONS } from "./authLanguageStorage";

/** Props do `LanguageSelector`. */
interface LanguageSelectorProps {
  /** Língua actualmente escolhida. */
  value: RawLanguageChoice;
  /** Chamado com a língua nova quando o aluno escolhe uma opção. */
  onChange: (lang: RawLanguageChoice) => void;
}

/**
 * Botão com a bandeira e o nome da língua actual que abre a lista das línguas
 * disponíveis. A lista fecha ao escolher uma opção ou ao clicar fora.
 */
export const LanguageSelector: React.FC<LanguageSelectorProps> = ({ value, onChange }) => {
  const { t } = useTranslation();
  /** Lista de línguas aberta. */
  const [open, setOpen] = useState(false);
  /** Caixa do selector, para distinguir os cliques de dentro dos de fora. */
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", handleClickOutside);
    document.addEventListener("keydown", handleEscape);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      document.removeEventListener("keydown", handleEscape);
    };
  }, [open]);

  const handleSelect = (lang: RawLanguageChoice) => {
    onChange(lang);
    window.localStorage.setItem(AUTH_LANG_STORAGE_KEY, lang);
    setOpen(false);
  };

  const currentMeta = LANGUAGE_META[value];

  return (
    <div ref={containerRef} className="authhome-lang-selector">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label={t("authLanguageSelectorLabel")}
        className="min-h-11 min-w-11 authhome-lang-trigger"
      >
        <FlagIcon countryCode={currentMeta.countryCode} size={18} />
        <span>{value === "en" ? "EN" : value.toUpperCase()}</span>
        <ChevronDown size={14} className={`transition-transform ${open ? "rotate-180" : ""}`} />
      </button>

      {open && (
        <ul role="listbox" aria-label={t("authLanguageSelectorLabel")} className="authhome-lang-menu">
          {AUTH_LANGUAGE_OPTIONS.map((lang) => {
            const meta = LANGUAGE_META[lang];
            return (
              <li key={lang} role="presentation">
                <button
                  type="button"
                  role="option"
                  aria-selected={lang === value}
                  onClick={() => handleSelect(lang)}
                  className={`min-h-11 min-w-11 authhome-lang-option ${lang === value ? "authhome-lang-option-active" : ""}`}
                >
                  <FlagIcon countryCode={meta.countryCode} size={18} />
                  <span>{lang === "en" ? "English" : meta.label}</span>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
};
