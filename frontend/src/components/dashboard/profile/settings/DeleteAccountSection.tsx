/**
 * src/components/dashboard/profile/settings/DeleteAccountSection.tsx
 *
 * Secção "Apagar conta" das definições do perfil, destacada a vermelho:
 * aviso, password actual e confirmação escrevendo "DELETE". Apagada a conta,
 * o formulário dá lugar ao aviso de que a sessão vai ser terminada, que o
 * `useAccountDeletion` termina sozinho passados uns segundos.
 */
import React from "react";
import { Eye, EyeOff, Loader2, Trash2 } from "lucide-react";
import { SettingsSection } from "./SettingsSection";
import { SettingsErrorRow } from "./SettingsErrorRow";
import { SettingsSuccessRow } from "./SettingsSuccessRow";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import type { UseAccountDeletionReturn } from "../../../../hooks/dashboard/profile/settings/useAccountDeletion";

/** Props da `DeleteAccountSection`. */
interface DeleteAccountSectionProps {
  /** Estado e acções do apagar conta (`useAccountDeletion`). */
  settings: UseAccountDeletionReturn;
}

/**
 * Desenha o aviso, os dois campos de confirmação e o botão de apagar. Depois
 * de a conta ser apagada, dá lugar ao aviso da saída em curso.
 */
export const DeleteAccountSection: React.FC<DeleteAccountSectionProps> = ({ settings }) => {
  const { t } = useTranslation();
  const {
    deletePassword,
    showDeletePassword,
    deleteConfirmText,
    isDeletingAccount,
    deleteAccountError,
    accountDeleted,
    canDeleteAccount,
    setDeletePassword,
    setShowDeletePassword,
    setDeleteConfirmText,
    handleDeleteAccount,
  } = settings;

  return (
    <SettingsSection
      icon={<Trash2 size={16} className="text-red-300" />}
      title={t("deleteAccount")}
      hint={t("deleteAccountWarning")}
      hintTone="danger"
    >
      {accountDeleted ? (
        <div className="flex flex-col gap-3">
          <SettingsSuccessRow message={t("accountDeletedMessage")} />
          {/* A saída é automática: não há botão para carregar. */}
          <p
            role="status"
            aria-live="polite"
            className="flex items-center justify-center gap-2 text-xs font-bold text-white/80"
          >
            <Loader2 size={14} className="animate-spin" aria-hidden="true" />
            {t("accountDeletedSessionEnding")}
          </p>
        </div>
  ) : (
        <div className="p-4 rounded-2xl border border-red-500/20 bg-red-500/5 space-y-4">
          {deleteAccountError && (
            <SettingsErrorRow message={deleteAccountError} id="delete-account-error" />
          )}

          <div className="relative">
            <input
              type={showDeletePassword ? "text" : "password"}
              value={deletePassword}
              onChange={(e) => setDeletePassword(e.target.value)}
              placeholder={t("currentPasswordPlaceholder")}
              aria-label={t("currentPasswordPlaceholder")}
              aria-invalid={!!deleteAccountError}
              aria-describedby={deleteAccountError ? "delete-account-error" : undefined}
              autoComplete="current-password"
              className="form-input form-input-danger pr-12"
            />
            <button
              type="button"
              onClick={() => setShowDeletePassword(!showDeletePassword)}
              aria-label={
                showDeletePassword ? t("hidePassword") : t("showPassword")
              }
              aria-pressed={showDeletePassword}
              className="min-h-11 min-w-11 absolute right-4 top-1/2 -translate-y-1/2 text-white/80 hover:text-white transition-all"
            >
              {showDeletePassword ? (
                <EyeOff size={18} aria-hidden="true" />
              ) : (
                <Eye size={18} aria-hidden="true" />
              )}
              </button>
            </div>

          <div>
            <input
              type="text"
              value={deleteConfirmText}
              onChange={(e) => setDeleteConfirmText(e.target.value)}
              placeholder={t("typeDeleteToConfirm")}
              aria-label={t("typeDeleteToConfirm")}
              className="form-input form-input-danger"
            />
          </div>

          <button
            type="button"
            onClick={handleDeleteAccount}
            disabled={!canDeleteAccount || isDeletingAccount}
            className="w-full py-4 bg-red-800 text-white font-black rounded-2xl uppercase text-xs tracking-[0.2em] hover:bg-red-800 transition-all shadow-lg shadow-red-600/20 active:scale-95 disabled:opacity-40 disabled:pointer-events-none flex items-center justify-center gap-2"
          >
            {isDeletingAccount ? (
              <>
                <Loader2 size={14} className="animate-spin" />
                {t("deletingAccount")}
              </>
            ) : (
              t("deleteAccountButton")
            )}
          </button>
        </div>
      )}
    </SettingsSection>
  );
};
