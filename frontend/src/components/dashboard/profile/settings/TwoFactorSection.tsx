/**
 * src/components/dashboard/profile/settings/TwoFactorSection.tsx
 *
 * Secção "Autenticação em dois passos" das definições do perfil. Sem 2FA:
 * botão para activar. Na activação: QR code, segredo e campo do código.
 * Depois de confirmar: códigos de recuperação. Com 2FA activo: um botão para
 * gerar um lote novo de códigos e outro para desactivar, ambos com a password
 * actual. O lote novo reaproveita o ecrã dos códigos de recuperação.
 */
import React, { useState } from "react";
import { Loader2, ShieldCheck } from "lucide-react";
import { SettingsSection } from "./SettingsSection";
import { SettingsErrorRow } from "./SettingsErrorRow";
import { SettingsSuccessRow } from "./SettingsSuccessRow";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import type { UseTwoFactorReturn } from "../../../../hooks/dashboard/profile/settings/useTwoFactor";
import {
  TWO_FACTOR_CODE_LENGTH,
  isTwoFactorCodeComplete,
} from "../../../../hooks/dashboard/profile/settings/useTwoFactor";

/** Props da `TwoFactorSection`. */
interface TwoFactorSectionProps {
  /** Estado e acções da verificação em dois passos (`useTwoFactor`). */
  twoFactor: UseTwoFactorReturn;
  /** true quando o perfil tem a 2FA activa. */
  twoFactorEnabled: boolean;
}

/**
 * Desenha o estado da 2FA e o que ela pede a seguir: activar (QR, código de
 * confirmação e códigos de recuperação) ou desactivar com a password.
 */
export const TwoFactorSection: React.FC<TwoFactorSectionProps> = ({
  twoFactor,
  twoFactorEnabled,
}) => {
  const { t } = useTranslation();
  /** Os códigos de recuperação acabaram de ser copiados; confirma-o no botão. */
  const [codesCopied, setCodesCopied] = useState(false);
  return (
    <SettingsSection
      icon={<ShieldCheck size={16} className="text-indigo-300" />}
      title={t("twoFactorAuth")}
      hint={t("twoFactorDesc")}
    >
      {twoFactor.setupStep === "backup_codes" ? (
        <div className="space-y-4">
          {/* O mesmo passo serve a primeira activação e um lote novo de códigos
              pedido mais tarde: numa conta que já a tem activa, «está agora
              activa» não descreve o que acabou de acontecer. O twoFactorEnabled
              distingue os dois porque o perfil só é actualizado no fim da
              primeira activação (useTwoFactor.handleFinishBackupCodes). */}
          <SettingsSuccessRow
            message={twoFactorEnabled ? t("twoFactorIsEnabled") : t("twoFactorEnabledSuccess")}
          />
          <p className="text-white/80 text-xs font-medium leading-relaxed px-1">
            {t("backupCodesWarning")}
          </p>
          <div className="grid grid-cols-2 gap-2 p-4 rounded-2xl bg-white/5 border border-white/10">
            {twoFactor.backupCodes?.map((code) => (
              <span
                key={code}
                className="text-white font-mono text-sm text-center py-1 select-all"
              >
                {code}
              </span>
            ))}
          </div>
          <p className="px-1 text-xs font-medium leading-relaxed text-white/80">
            {t("backupCodesLostHint")}
          </p>
          <button
            type="button"
            onClick={() => void twoFactor.copyBackupCodes().then(setCodesCopied)}
            className="w-full py-4 bg-white/5 border border-white/40 text-white font-bold rounded-2xl uppercase text-xs tracking-widest hover:bg-white/10 transition-all"
          >
            {t("copyBackupCodes")}
          </button>
          {codesCopied && (
            <SettingsSuccessRow message={t("backupCodesCopied")} />
          )}
          <button
            type="button"
            onClick={twoFactor.handleFinishBackupCodes}
            className="w-full py-4 bg-indigo-700 text-white font-black rounded-2xl uppercase text-xs tracking-widest hover:bg-indigo-700 transition-all shadow-lg shadow-indigo-600/20 active:scale-95"
          >
            {t("iSavedMyCodes")}
          </button>
        </div>
      ) : twoFactor.setupStep === "setup" ? (
        <div className="space-y-4">
          <p className="text-white/80 text-xs font-medium leading-relaxed px-1">
            {t("twoFactorSetupInstructions")}
          </p>
          {twoFactor.qrCode && (
            <div className="flex justify-center p-4 bg-white rounded-2xl">
              <img src={twoFactor.qrCode} alt={t("twoFactorAuth")} className="w-44 h-44" />
            </div>
          )}
          {twoFactor.manualSecret && (
            <p className="text-white/80 text-xs text-center font-mono select-all break-all px-2">
              {twoFactor.manualSecret}
            </p>
          )}
          {twoFactor.setupError && (
            <SettingsErrorRow message={twoFactor.setupError} id="two-factor-setup-error" />
          )}
          {/* Sem placeholder "123456": lê-se como um código já preenchido. O
              que se espera está nas instruções acima e na contagem abaixo. */}
          <input
            type="text"
            inputMode="numeric"
            autoComplete="one-time-code"
            maxLength={TWO_FACTOR_CODE_LENGTH}
            value={twoFactor.setupCode}
            onChange={(e) => twoFactor.setSetupCode(e.target.value.replace(/[^0-9]/g, ""))}
            aria-label={t("twoFactorAuth")}
            aria-invalid={!!twoFactor.setupError}
            aria-describedby={twoFactor.setupError ? "two-factor-setup-error two-factor-setup-code-help" : "two-factor-setup-code-help"}
            className="w-full text-center tracking-[0.4em] text-xl px-5 py-4 bg-white/5 border border-white/40 rounded-2xl text-white outline-none focus:bg-white/10 focus:border-indigo-500/50 transition-all"
          />
          {/* O contentor fica sempre no DOM: o campo aponta-lhe sempre com
              `aria-describedby`, e um id que aparece e desaparece deixa a
              referência pendurada. Vazio, o `empty:hidden` não lhe dá caixa. */}
          <div id="two-factor-setup-code-help" className="empty:hidden" aria-live="polite">
          {twoFactor.setupCode.length > 0 && twoFactor.setupCode.length < 6 && (
            <p
              className="text-center text-xs text-white/80"
            >
              {t("twoFactorSetupCodeProgress").replace(
                "{count}",
                String(twoFactor.setupCode.length),
              )}
            </p>
          )}
          </div>
          <div className="flex gap-3">
            <button
              type="button"
              onClick={twoFactor.handleCancelSetup}
              className="flex-1 py-4 bg-white/5 border border-white/40 text-white/80 font-bold rounded-2xl uppercase text-xs tracking-widest hover:bg-white/10 transition-all"
            >
              {t("cancel")}
            </button>
            <button
              type="button"
              onClick={twoFactor.handleConfirmSetup}
              disabled={
                !isTwoFactorCodeComplete(twoFactor.setupCode) ||
                twoFactor.isConfirmingSetup
              }
              className="flex-1 py-4 bg-indigo-700 text-white font-black rounded-2xl uppercase text-xs tracking-widest hover:bg-indigo-700 transition-all disabled:opacity-50 disabled:pointer-events-none flex items-center justify-center gap-2"
            >
              {twoFactor.isConfirmingSetup ? (
                <Loader2 size={14} className="animate-spin" />
              ) : (
                t("verifyCode")
              )}
            </button>
          </div>
        </div>
      ) : twoFactorEnabled ? (
        <div className="space-y-3">
          <SettingsSuccessRow message={t("twoFactorIsEnabled")} />
          {/* Gerar um lote novo de códigos de recuperação. É a saída de quem
              perdeu os códigos, e pede a password actual como a desactivação. */}
          {!twoFactor.showRegenerateForm ? (
            <button
              type="button"
              onClick={() => twoFactor.setShowRegenerateForm(true)}
              className="w-full py-4 bg-white/5 border border-white/40 text-white/80 font-black rounded-2xl uppercase text-xs tracking-[0.2em] hover:bg-white/10 transition-all"
            >
              {t("regenerateBackupCodes")}
            </button>
          ) : (
            <div className="space-y-3">
              <p className="text-white/80 text-xs font-medium leading-relaxed px-1">
                {t("regenerateBackupCodesWarning")}
              </p>
              {twoFactor.regenerateError && (
                <SettingsErrorRow
                  message={twoFactor.regenerateError}
                  id="two-factor-regenerate-error"
                />
              )}
              <input
                type="password"
                value={twoFactor.regeneratePassword}
                onChange={(e) => twoFactor.setRegeneratePassword(e.target.value)}
                placeholder={t("currentPasswordPlaceholder")}
                aria-label={t("currentPasswordPlaceholder")}
                aria-invalid={!!twoFactor.regenerateError}
                aria-describedby={twoFactor.regenerateError ? "two-factor-regenerate-error" : undefined}
                autoComplete="current-password"
                className="form-input"
              />
              <div className="flex gap-3">
                <button
                  type="button"
                  onClick={() => {
                    twoFactor.setShowRegenerateForm(false);
                    twoFactor.setRegeneratePassword("");
                  }}
                  className="flex-1 py-4 bg-white/5 border border-white/40 text-white/80 font-bold rounded-2xl uppercase text-xs tracking-widest hover:bg-white/10 transition-all"
                >
                  {t("cancel")}
                </button>
                <button
                  type="button"
                  onClick={twoFactor.handleRegenerateBackupCodes}
                  disabled={!twoFactor.regeneratePassword.trim() || twoFactor.isRegenerating}
                  className="flex-1 py-4 bg-indigo-700 text-white font-black rounded-2xl uppercase text-xs tracking-[0.2em] hover:bg-indigo-700 transition-all disabled:opacity-40 disabled:pointer-events-none flex items-center justify-center gap-2"
                >
                  {twoFactor.isRegenerating ? (
                    <Loader2 size={14} className="animate-spin" />
                  ) : (
                    t("regenerateBackupCodes")
                  )}
                </button>
              </div>
            </div>
          )}
          {!twoFactor.showDisableForm ? (
            <button
              type="button"
              onClick={() => twoFactor.setShowDisableForm(true)}
              className="w-full py-4 bg-white/5 border border-white/40 text-white/80 font-black rounded-2xl uppercase text-xs tracking-[0.2em] hover:bg-white/10 hover:text-red-300 transition-all"
            >
              {t("disableTwoFactor")}
            </button>
          ) : (
            <div className="space-y-3">
              {twoFactor.disableError && (
                <SettingsErrorRow message={twoFactor.disableError} id="two-factor-disable-error" />
              )}
              <input
                type="password"
                value={twoFactor.disablePassword}
                onChange={(e) => twoFactor.setDisablePassword(e.target.value)}
                placeholder={t("currentPasswordPlaceholder")}
                aria-label={t("currentPasswordPlaceholder")}
                aria-invalid={!!twoFactor.disableError}
                aria-describedby={twoFactor.disableError ? "two-factor-disable-error" : undefined}
                autoComplete="current-password"
                className="form-input form-input-danger"
              />
              <div className="flex gap-3">
                <button
                  type="button"
                  onClick={() => {
                    twoFactor.setShowDisableForm(false);
                    twoFactor.setDisablePassword("");
                  }}
                  className="flex-1 py-4 bg-white/5 border border-white/40 text-white/80 font-bold rounded-2xl uppercase text-xs tracking-widest hover:bg-white/10 transition-all"
                >
                  {t("cancel")}
                </button>
                <button
                  type="button"
                  onClick={twoFactor.handleDisable}
                  disabled={!twoFactor.disablePassword.trim() || twoFactor.isDisabling}
                  className="flex-1 py-4 bg-red-800 text-white font-black rounded-2xl uppercase text-xs tracking-[0.2em] hover:bg-red-800 transition-all disabled:opacity-40 disabled:pointer-events-none flex items-center justify-center gap-2"
                >
                  {twoFactor.isDisabling ? (
                    <Loader2 size={14} className="animate-spin" />
                  ) : (
                    t("disableTwoFactor")
                  )}
                </button>
              </div>
            </div>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          {twoFactor.setupError && (
            <SettingsErrorRow message={twoFactor.setupError} />
          )}
          <button
            type="button"
            onClick={twoFactor.handleStartSetup}
            disabled={twoFactor.isStartingSetup}
            className="w-full py-4 bg-indigo-700 text-white font-black rounded-2xl uppercase text-xs tracking-widest hover:bg-indigo-700 transition-all shadow-lg shadow-indigo-600/20 active:scale-95 disabled:opacity-50 disabled:pointer-events-none flex items-center justify-center gap-2"
          >
            {twoFactor.isStartingSetup ? (
              <Loader2 size={14} className="animate-spin" />
            ) : (
              t("enableTwoFactor")
            )}
          </button>
        </div>
      )}
    </SettingsSection>
  );
};
