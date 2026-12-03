/**
 * src/components/dashboard/profile/settings/UsernameSection.tsx
 *
 * Secção "Nome de utilizador" das definições do perfil: o campo, o estado da
 * verificação de disponibilidade por baixo, e o botão de gravar, activo só com
 * um nome livre e diferente do actual.
 */
import React from "react";
import { Check, Loader2, AtSign } from "lucide-react";
import { SettingsSection } from "./SettingsSection";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import type { UseUsernameSettingsReturn } from "../../../../hooks/dashboard/profile/settings/useUsernameSettings";

/** Props da `UsernameSection`. */
interface UsernameSectionProps {
  /** Estado e acções da edição do nome de utilizador (`useUsernameSettings`). */
  settings: UseUsernameSettingsReturn;
}

/** Desenha o campo, o estado da verificação e o botão de gravar. */
export const UsernameSection: React.FC<UsernameSectionProps> = ({ settings }) => {
  const { t } = useTranslation();
  const {
    editUsername,
    setEditUsername,
    usernameStatus,
    usernameError,
    isSavingUsername,
    usernameSaved,
    canSaveUsername,
    handleSaveUsername,
  } = settings;

  const invalid = usernameStatus === "taken" || usernameStatus === "invalid";

  return (
    <SettingsSection
      icon={<AtSign size={16} className="text-indigo-300" />}
      title={t("usernameSetting")}
      hint={t("usernameHint")}
      saved={usernameSaved}
    >
      <div>
        <input
          type="text"
          value={editUsername}
          onChange={(e) => setEditUsername(e.target.value)}
          placeholder={t("usernameSetting")}
          aria-label={t("usernameSetting")}
          aria-invalid={invalid}
          aria-describedby="settings-username-status"
          autoComplete="username"
          maxLength={30}
          className={`form-input ${invalid ? "form-input-danger border-red-500/60" : ""}`}
        />
        {/* Uma linha só por baixo do campo: a dica enquanto não há nada a
            dizer, e o resultado da verificação quando há. Região viva, para o
            resultado ser anunciado sem o campo perder o foco. */}
        <p
          id="settings-username-status"
          role="status"
          aria-live="polite"
          className={`px-2 mt-1.5 text-xs font-medium ${
            invalid
              ? "text-red-300"
              : usernameStatus === "available"
                ? "text-emerald-300"
                : "text-white/60"
          }`}
        >
          {usernameError ? (
            usernameError
          ) : usernameStatus === "checking" ? (
            <span className="inline-flex items-center gap-1.5">
              <Loader2 size={12} className="animate-spin" aria-hidden="true" />
              {t("usernameChecking")}
            </span>
          ) : usernameStatus === "available" ? (
            <span className="inline-flex items-center gap-1.5">
              <Check size={12} aria-hidden="true" />
              {t("usernameFree")}
            </span>
          ) : (
            ""
          )}
        </p>
      </div>
      <button
        type="button"
        onClick={handleSaveUsername}
        disabled={!canSaveUsername || isSavingUsername}
        className="w-full py-4 bg-indigo-700 text-white font-black rounded-2xl uppercase text-xs tracking-widest hover:bg-indigo-700 transition-all shadow-lg shadow-indigo-600/20 active:scale-95 disabled:opacity-50 disabled:pointer-events-none flex items-center justify-center gap-2"
      >
        {isSavingUsername ? (
          <>
            <Loader2 size={14} className="animate-spin" />
            {t("savingChanges")}
          </>
        ) : (
          t("saveChanges")
        )}
      </button>
    </SettingsSection>
  );
};
