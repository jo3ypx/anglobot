/**
 * src/pages/onboarding/TwoFactorSetupStep.tsx
 *
 * Activação da verificação em dois passos no primeiro acesso, para quem a
 * pediu no formulário de registo (`UserProfile.two_factor_requested`).
 *
 * Porque é aqui e não no registo: no formulário de registo não há sessão nem
 * email verificado, e o segredo TOTP não pode ser mostrado a quem ainda não
 * provou ser dono do email. O que o registo guarda é a intenção; a activação
 * acontece na primeira vez que a pessoa entra, antes do onboarding começar.
 *
 * Reaproveita o `useTwoFactor` das definições do perfil — os mesmos endpoints,
 * o mesmo QR code, o mesmo campo de código e os mesmos códigos de recuperação
 * mostrados uma única vez. Saltar limpa a intenção
 * (`PATCH /api/auth/me/ {two_factor_requested: false}`), para o passo não
 * voltar a aparecer; activar limpa-a no servidor.
 *
 * O botão back fica preso a este ecrã (`useBackBlocked`) e um refresh a meio
 * traz o aviso de saída do browser (o ProtectedRoute trata `/onboarding` como
 * rota com progresso não guardado). O que um refresh perde é o QR code e o
 * código escrito, e o passo recomeça — o segredo é substituído no
 * `POST /api/auth/2fa/setup/` seguinte.
 *
 * Os códigos de recuperação **não são guardados em sítio nenhum** do browser:
 * são segredos de longa duração e o servidor só tem o hash. Com eles no ecrã,
 * sair da página pede confirmação ao browser (`useTwoFactor`), há um botão
 * para os copiar de uma vez, e o ecrã diz como gerar um lote novo caso se
 * perca (perfil, com a password).
 */
import React, { useCallback, useState } from "react";
import { Loader2, ShieldCheck } from "lucide-react";
import { useAuthFetch } from "../../hooks/auth/useAuthFetch";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { useTwoFactor } from "../../hooks/dashboard/profile/settings/useTwoFactor";
import { useBackBlocked } from "../../lib/historyBuffer";

/** O que o passo da verificação em dois passos recebe de quem o mostra. */
interface TwoFactorSetupStepProps {
  /** Chamado quando o passo termina: activado ou saltado. */
  onDone: () => void;
}

/** O passo que activa a verificação em dois passos antes de o onboarding começar. */
export const TwoFactorSetupStep: React.FC<TwoFactorSetupStepProps> = ({ onDone }) => {
  const { t } = useTranslation();
  const [codesCopied, setCodesCopied] = useState(false);
  const authFetch = useAuthFetch();

  /** Limpa a intenção e segue para o onboarding. */
  const clearAndContinue = useCallback(() => {
    void authFetch("/api/auth/me/", {
      method: "PATCH",
      json: { two_factor_requested: false },
    }).catch(() => {
      /* silent — o passo não pode prender o utilizador aqui */
    });
    onDone();
  }, [onDone, authFetch]);

  const twoFactor = useTwoFactor(onDone, onDone);
  // O back do browser sairia deste ecrã sem a activação feita nem saltada.
  useBackBlocked(true);

  return (
    <div className="authhome-bg">
      <div className="authhome-mesh" />
      <div className="auth-panel space-y-6 text-center">
        <div className="icon-badge-lg-neutral mx-auto">
          <ShieldCheck size={26} className="text-indigo-300" />
        </div>
        <h1 className="auth-title-sm">{t("twoFactorAuth")}</h1>

        {twoFactor.setupStep === "idle" && (
          <>
            <p className="auth-microcopy">{t("twoFactorSetupWelcome")}</p>
            <button
              type="button"
              onClick={twoFactor.handleStartSetup}
              disabled={twoFactor.isStartingSetup}
              className="cta-btn-primary min-h-11 disabled:opacity-50"
            >
              {twoFactor.isStartingSetup ? (
                <Loader2 size={14} className="mx-auto animate-spin" />
              ) : (
                t("enableTwoFactor")
              )}
            </button>
            <button
              type="button"
              onClick={clearAndContinue}
              className="min-h-11 w-full rounded-2xl py-4 text-xs font-bold uppercase tracking-widest text-white/80 transition-all hover:bg-white/5 hover:text-white"
            >
              {t("twoFactorSetupSkip")}
            </button>
          </>
        )}

        {twoFactor.setupStep === "setup" && (
          <>
            <p className="auth-microcopy">{t("twoFactorSetupInstructions")}</p>
            {twoFactor.qrCode && (
              <div className="flex justify-center rounded-2xl bg-white p-4">
                <img src={twoFactor.qrCode} alt={t("twoFactorAuth")} className="h-44 w-44" />
              </div>
            )}
            {twoFactor.manualSecret && (
              <p className="select-all break-all px-2 text-center font-mono text-xs text-white/80">
                {twoFactor.manualSecret}
              </p>
            )}
            {twoFactor.setupError && (
              <p className="auth-error-text">{twoFactor.setupError}</p>
            )}
            <input
              type="text"
              inputMode="numeric"
              autoComplete="one-time-code"
              maxLength={6}
              value={twoFactor.setupCode}
              onChange={(e) => twoFactor.setSetupCode(e.target.value.replace(/[^0-9]/g, ""))}
              aria-label={t("twoFactorAuth")}
              aria-describedby="onboarding-2fa-code-help"
              className="w-full rounded-2xl border border-white/40 bg-white/5 px-5 py-4 text-center text-xl tracking-[0.4em] text-white shadow-inner outline-none transition-all focus:border-indigo-500/50 focus:bg-white/10"
            />
            {/* O contentor fica sempre no DOM: é o alvo do `aria-describedby`
                do campo. Vazio, o `empty:hidden` não lhe dá caixa. */}
            <div id="onboarding-2fa-code-help" className="empty:hidden" aria-live="polite">
            {twoFactor.setupCode.length > 0 && twoFactor.setupCode.length < 6 && (
              <p className="text-xs text-white/80">
                {t("twoFactorSetupCodeProgress").replace(
                  "{count}",
                  String(twoFactor.setupCode.length),
                )}
              </p>
            )}
            </div>
            <button
              type="button"
              onClick={twoFactor.handleConfirmSetup}
              disabled={twoFactor.setupCode.length < 6 || twoFactor.isConfirmingSetup}
              className="cta-btn-primary min-h-11 disabled:opacity-50"
            >
              {twoFactor.isConfirmingSetup ? (
                <Loader2 size={14} className="mx-auto animate-spin" />
              ) : (
                t("verifyCode")
              )}
            </button>
            <button
              type="button"
              onClick={clearAndContinue}
              className="min-h-11 w-full rounded-2xl py-4 text-xs font-bold uppercase tracking-widest text-white/80 transition-all hover:bg-white/5 hover:text-white"
            >
              {t("twoFactorSetupSkip")}
            </button>
          </>
        )}

        {twoFactor.setupStep === "backup_codes" && twoFactor.backupCodes && (
          <>
            <p className="auth-microcopy">{t("backupCodesWarning")}</p>
            <ul className="grid grid-cols-2 gap-2 rounded-2xl border border-white/10 bg-black/20 p-4 font-mono text-sm text-white">
              {twoFactor.backupCodes.map((code) => (
                <li key={code} className="select-all">
                  {code}
                </li>
              ))}
            </ul>
            <p className="text-xs text-white/80">{t("backupCodesLostHint")}</p>
            <button
              type="button"
              onClick={() => void twoFactor.copyBackupCodes().then(setCodesCopied)}
              className="min-h-11 w-full rounded-2xl border border-white/40 bg-white/5 py-4 text-xs font-bold uppercase tracking-widest text-white transition-all hover:bg-white/10"
            >
              {t("copyBackupCodes")}
            </button>
            {codesCopied && (
              <p className="text-xs text-emerald-300">{t("backupCodesCopied")}</p>
            )}
            <button
              type="button"
              onClick={twoFactor.handleFinishBackupCodes}
              className="cta-btn-primary min-h-11"
            >
              {t("iSavedMyCodes")}
            </button>
          </>
        )}
      </div>
    </div>
  );
};
