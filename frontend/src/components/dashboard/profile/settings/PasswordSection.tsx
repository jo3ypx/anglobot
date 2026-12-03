/**
 * src/components/dashboard/profile/settings/PasswordSection.tsx
 *
 * Secção "Mudar password" das definições do perfil: password actual, nova
 * password e confirmação. Depois de mudar, mostra o botão para terminar a
 * sessão.
 */
import React from "react";
import { Loader2, Lock } from "lucide-react";
import { SettingsSection } from "./SettingsSection";
import { SettingsErrorRow } from "./SettingsErrorRow";
import { SessionEndedNotice } from "./SessionEndedNotice";
import { PasswordField } from "./PasswordField";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import type { UsePasswordChangeReturn } from "../../../../hooks/dashboard/profile/settings/usePasswordChange";
import { FieldRequirements } from "../../../common/FieldRequirements";
import { passwordRequirements, PASSWORD_RULES_NOTE_KEY } from "../../../../lib/passwordRules";

/** Props da `PasswordSection`. */
interface PasswordSectionProps {
  /** Estado e acções da mudança de password (`usePasswordChange`). */
  settings: UsePasswordChangeReturn;
}

/**
 * Desenha os três campos de password, a lista de requisitos da nova e o botão
 * de gravar, activo só quando os três estão válidos.
 */
export const PasswordSection: React.FC<PasswordSectionProps> = ({ settings }) => {
  const { t } = useTranslation();
  const {
    currentPassword,
    newPassword,
    confirmNewPassword,
    showCurrentPassword,
    showNewPassword,
    showConfirmPassword,
    passwordFieldErrors,
    passwordGeneralError,
    isChangingPassword,
    passwordChangeSuccess,
    canChangePassword,
    setCurrentPassword,
    setNewPassword,
    setConfirmNewPassword,
    setShowCurrentPassword,
    setShowNewPassword,
    setShowConfirmPassword,
    handleChangePassword,
  } = settings;

  return (
    <SettingsSection
      icon={<Lock size={16} className="text-indigo-300" />}
      title={t("changePassword")}
      hint={t("changePasswordHint")}
    >
      {passwordChangeSuccess ? (
        <SessionEndedNotice message={t("passwordChangedRelogin")} />
      ) : (
        <>
          {passwordGeneralError && (
            <SettingsErrorRow message={passwordGeneralError} id="settings-password-general-error" />
          )}

          <PasswordField
            value={currentPassword}
            onChange={setCurrentPassword}
            visible={showCurrentPassword}
            onToggleVisible={() => setShowCurrentPassword(!showCurrentPassword)}
            placeholder={t("currentPasswordPlaceholder")}
            autoComplete="current-password"
            error={passwordFieldErrors.current_password}
          />

          <PasswordField
            value={newPassword}
            onChange={setNewPassword}
            visible={showNewPassword}
            onToggleVisible={() => setShowNewPassword(!showNewPassword)}
            placeholder={t("newPasswordPlaceholder")}
            autoComplete="new-password"
            error={passwordFieldErrors.password}
            describedBy="settings-password-rules"
          />

          <PasswordField
            value={confirmNewPassword}
            onChange={setConfirmNewPassword}
            visible={showConfirmPassword}
            onToggleVisible={() => setShowConfirmPassword(!showConfirmPassword)}
            placeholder={t("confirmNewPasswordPlaceholder")}
            autoComplete="new-password"
            error={passwordFieldErrors.confirm_password}
          />

          {/* Regras a cumprir, iguais às do registo e da recuperação, em vez
              da linha fixa "Min. 8 characters" sempre no ecrã. */}
          <FieldRequirements
            rules={passwordRequirements(newPassword)}
            show={newPassword.length > 0}
            id="settings-password-rules"
            note={t(PASSWORD_RULES_NOTE_KEY)}
          />

          <button
            type="button"
            onClick={handleChangePassword}
            disabled={!canChangePassword || isChangingPassword}
            className="w-full py-4 bg-indigo-700 text-white font-black rounded-2xl uppercase text-xs tracking-widest hover:bg-indigo-700 transition-all shadow-lg shadow-indigo-600/20 active:scale-95 disabled:opacity-50 disabled:pointer-events-none flex items-center justify-center gap-2"
          >
            {isChangingPassword ? (
              <>
                <Loader2 size={14} className="animate-spin" />
                {t("changingPassword")}
              </>
            ) : (
              t("changePasswordButton")
            )}
          </button>
        </>
      )}
    </SettingsSection>
  );
};
