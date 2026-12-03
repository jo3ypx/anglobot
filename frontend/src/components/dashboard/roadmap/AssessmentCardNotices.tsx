/**
 * src/components/dashboard/roadmap/AssessmentCardNotices.tsx
 *
 * Avisos dos cartões do exame de nível e do Progress Check: instalar a app
 * (browser de telemóvel), dispositivo sem ecrã inteiro, e tempo até à próxima
 * tentativa.
 */
import React, { useState } from "react";
import { Clock, Download, Share } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { usePWA, hasFullscreenAPI } from "../../../hooks/pwa/usePWA";
import { useInstallPrompt } from "../../../hooks/pwa/useInstallPrompt";

/**
 * Pede para instalar a app antes de começar, num browser de telemóvel.
 *
 * Dois caminhos, porque os browsers não dão o mesmo. Onde o browser deixa a
 * página pedir a instalação (Chrome e derivados), há um botão que a pede. No
 * iPhone e no iPad não existe pedido nenhum — a instalação é Partilhar →
 * Adicionar ao ecrã principal, feita à mão —, por isso ficam as instruções.
 *
 * O terceiro caso é o browser ainda não ter decidido que a página é
 * instalável: o `beforeinstallprompt` chega alguns instantes depois de a
 * página abrir, e pode não chegar de todo. Enquanto não chega, valem as
 * instruções, que servem para os dois sistemas.
 */
export const InstallAppNotice: React.FC = () => {
  const { t } = useTranslation();
  const { isIOS } = usePWA();
  const { canPrompt, promptInstall } = useInstallPrompt();
  /** O pedido foi mostrado e o aluno recusou. */
  const [dismissed, setDismissed] = useState(false);

  const handleInstall = async () => {
    const accepted = await promptInstall();
    if (!accepted) setDismissed(true);
  };

  // Sem Fullscreen API, instalar a app não muda nada: o aviso diz o que há a
  // fazer em vez de pedir uma instalação que não resolve.
  if (!hasFullscreenAPI()) {
    return (
      <p className="text-white/80 text-xs leading-relaxed text-center max-w-xs">
        {t("unsupportedDeviceNotice")}
      </p>
    );
  }

  return (
    <div className="flex flex-col items-center gap-3 text-center max-w-xs">
      <p className="text-white/80 text-xs leading-relaxed">
        {t("installAppFirst")}
      </p>

      {canPrompt && !isIOS ? (
        <button
          type="button"
          onClick={handleInstall}
          className="flex items-center gap-2 px-5 py-2.5 rounded-full bg-indigo-500/20 border border-indigo-500/40 text-indigo-200 text-xs font-black uppercase tracking-widest hover:bg-indigo-500/30 hover:text-white transition-all active:scale-95"
        >
          <Download size={14} />
          {t("installAppButton")}
        </button>
      ) : (
        <p className="flex items-start gap-2 text-indigo-400/60 text-xs leading-relaxed">
          {isIOS && <Share size={14} className="mt-0.5 shrink-0" />}
          {isIOS ? t("addToHomeScreenIOS") : t("addToHomeScreenInstructions")}
        </p>
      )}

      {dismissed && (
        <p className="text-white/60 text-xs leading-relaxed">
          {t("installAppDismissed")}
        </p>
      )}
    </div>
  );
};

/** O que a contagem precisa para se desenhar. */
interface NextAttemptCountdownProps {
  /** Tempo até à próxima tentativa, já formatado. */
  countdown: string;
}

/** Tempo até à próxima tentativa, durante o período de espera. */
export const NextAttemptCountdown: React.FC<NextAttemptCountdownProps> = ({ countdown }) => {
  const { t } = useTranslation();
  return (
    <div className="flex items-center gap-2 text-amber-300/60 text-xs font-bold uppercase tracking-widest">
      <Clock size={14} />
      {t("nextAttemptIn")} {countdown}
    </div>
  );
};
