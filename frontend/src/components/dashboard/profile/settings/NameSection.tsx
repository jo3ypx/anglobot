/**
 * src/components/dashboard/profile/settings/NameSection.tsx
 *
 * Secção "Nome" das definições do perfil: primeiro e último nome, com erro
 * por campo, e botão para gravar.
 */
import React from "react";
import { Loader2, User } from "lucide-react";
import { SettingsSection } from "./SettingsSection";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import type { UseNameSettingsReturn } from "../../../../hooks/dashboard/profile/settings/useNameSettings";

/** Props da `NameSection`. */
interface NameSectionProps {
  /** Estado e acções da edição do nome (`useNameSettings`). */
  settings: UseNameSettingsReturn;
}

/**
 * Desenha os campos do primeiro e do último nome, com o erro de cada um por
 * baixo, e o botão de gravar, activo só com os dois válidos.
 */
export const NameSection: React.FC<NameSectionProps> = ({ settings }) => {
  const { t } = useTranslation();
  const {
    editFirstName,
    editLastName,
    setEditFirstName,
    setEditLastName,
    isSavingName,
    nameSaved,
    handleSaveName,
    nameFieldErrors,
    canSaveName,
  } = settings;

  return (
    <SettingsSection
      icon={<User size={16} className="text-indigo-300" />}
      title={t("nameSetting")}
      hint={t("nameSettingHint")}
      saved={nameSaved}
    >
      <div>
        <input
          type="text"
          value={editFirstName}
          onChange={(e) => setEditFirstName(e.target.value)}
          placeholder={t("firstNamePlaceholder")}
          aria-label={t("firstNamePlaceholder")}
          aria-invalid={!!nameFieldErrors.firstName}
          aria-describedby={nameFieldErrors.firstName ? "settings-first-name-error" : undefined}
          maxLength={50}
          className={`form-input ${
            nameFieldErrors.firstName
              ? "form-input-danger border-red-500/60"
              : ""
          }`}
        />
        {nameFieldErrors.firstName && (
          <p id="settings-first-name-error" role="alert" className="text-red-300 text-xs font-medium px-2 mt-1.5">
            {nameFieldErrors.firstName}
          </p>
        )}
      </div>
      <div>
        <input
          type="text"
          value={editLastName}
          onChange={(e) => setEditLastName(e.target.value)}
          placeholder={t("lastNamePlaceholder")}
          aria-label={t("lastNamePlaceholder")}
          aria-invalid={!!nameFieldErrors.lastName}
          aria-describedby={nameFieldErrors.lastName ? "settings-last-name-error" : undefined}
          maxLength={50}
          className={`form-input ${
            nameFieldErrors.lastName
              ? "form-input-danger border-red-500/60"
              : ""
          }`}
        />
        {nameFieldErrors.lastName && (
          <p id="settings-last-name-error" role="alert" className="text-red-300 text-xs font-medium px-2 mt-1.5">
            {nameFieldErrors.lastName}
          </p>
        )}
      </div>
      <button
        type="button"
        onClick={handleSaveName}
        disabled={!canSaveName || isSavingName}
        className="w-full py-4 bg-indigo-700 text-white font-black rounded-2xl uppercase text-xs tracking-widest hover:bg-indigo-700 transition-all shadow-lg shadow-indigo-600/20 active:scale-95 disabled:opacity-50 disabled:pointer-events-none flex items-center justify-center gap-2"
      >
        {isSavingName ? (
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
