/**
 * src/components/common/AlertBanner.tsx
 *
 * Faixa de aviso por cima do conteúdo, com um ícone, o texto e um botão de
 * fechar opcional. É o desenho único dos avisos em faixa da app: o de
 * actualizar a página (RefreshWarningBanner.tsx) e o do modo revisão
 * (ReviewModeNotice.tsx) usam-no, e qualquer aviso novo do mesmo género entra
 * por aqui em vez de trazer medidas próprias.
 *
 * O tom escolhe as cores e mais nada: o tamanho do texto, o do ícone, o recuo
 * e o peso são os mesmos nos dois, porque dois avisos no mesmo ecrã com
 * tamanhos diferentes fazem o mais pequeno parecer menos importante do que é.
 */
import React from "react";
import { AlertCircle, AlertTriangle, X as XIcon, type LucideIcon } from "lucide-react";
import { useTranslation } from "../../hooks/i18n/useTranslation";

/** Gravidade do aviso, que decide as cores e o ícone por omissão. */
export type AlertBannerTone = "warning" | "neutral";

/** Cores e ícone de cada tom. */
const TONE: Record<AlertBannerTone, { box: string; icon: string; close: string; Icon: LucideIcon }> = {
  // Âmbar: o que o aluno perde se não parar para ler.
  warning: {
    box: "border-amber-400/70 bg-amber-500/20 text-amber-100",
    icon: "text-amber-100",
    close: "text-amber-200 hover:text-white",
    Icon: AlertTriangle,
  },
  // Neutro: o que explica o estado do ecrã, sem nada em risco.
  neutral: {
    box: "border-white/25 bg-white/10 text-white",
    icon: "text-white/80",
    close: "text-white/80 hover:text-white",
    Icon: AlertCircle,
  },
};

/** O que a faixa precisa para se desenhar. */
interface AlertBannerProps {
  /** Texto do aviso, já traduzido. */
  message: string;
  /** Gravidade; por omissão, "warning". */
  tone?: AlertBannerTone;
  /** Fecha a faixa; sem isto não há botão de fechar. */
  onDismiss?: () => void;
}

/** Desenha a faixa com o ícone do tom, o texto e, com `onDismiss`, o X. */
export const AlertBanner: React.FC<AlertBannerProps> = ({ message, tone = "warning", onDismiss }) => {
  const { t } = useTranslation();
  const { box, icon, close, Icon } = TONE[tone];
  return (
    <div
      role="status"
      className={`flex shrink-0 items-center justify-center gap-3 rounded-xl border-2 px-5 py-4 text-center text-base font-bold ${box}`}
    >
      <Icon size={24} aria-hidden="true" className={`shrink-0 ${icon}`} />
      <span>{message}</span>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          aria-label={t("close")}
          className={`ml-1 min-h-11 min-w-11 shrink-0 transition-colors ${close}`}
        >
          <XIcon size={18} />
        </button>
      )}
    </div>
  );
};
