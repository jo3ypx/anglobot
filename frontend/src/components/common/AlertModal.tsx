/**
 * src/components/common/AlertModal.tsx
 *
 * Modal de alerta com ícone, título e texto. Só fecha por acção do
 * utilizador (não fecha ao clicar fora). Por omissão tem o botão "Got it",
 * que fecha, com a cor de acção principal da app (`cta-btn-primary`, indigo);
 * `cta` substitui-o por uma acção própria (null esconde-o) e
 * `secondaryCta` acrescenta um segundo botão. `variant` "success" usa o
 * visto verde em vez do triângulo de aviso.
 */
import React from "react";
import { AlertTriangle, Check } from "lucide-react";
import { Modal } from "./Modal";
import { useTranslation } from "../../hooks/i18n/useTranslation";

/** Props do `AlertModal`. */
interface AlertModalProps {
  /** Modal visível. */
  isOpen: boolean;
  /** Chamado pelo botão por omissão e pelo Esc. */
  onClose: () => void;
  /** Texto do `<h2>` do modal. */
  title: string;
  /**
   * Texto do parágrafo por baixo do título. Aceita nós React para os casos em
   * que parte do texto é destacada — por exemplo o endereço de email nas
   * confirmações de envio, que se distingue com `<EmphasisedValue>`.
   */
  body: React.ReactNode;
  /** Id do `<h2>`, referido pelo `aria-labelledby` do diálogo. */
  labelledBy?: string;
  /** "warning" (triângulo vermelho) ou "success" (visto verde). */
  variant?: "warning" | "success";
  /** Ícone que substitui o do `variant`. */
  icon?: React.ReactNode;
  /** Classe do círculo à volta do ícone, em vez da do `variant`. */
  iconBg?: string;
  /** Botão principal em vez do "Got it"; `null` não desenha botão nenhum. */
  cta?: { label: string; onClick: () => void; disabled?: boolean } | null;
  /** Segundo botão, desenhado por baixo do principal. */
  secondaryCta?: { label: string; onClick: () => void };
}

/** Desenha o modal: ícone, título, texto e os botões. */
export const AlertModal: React.FC<AlertModalProps> = ({
  isOpen,
  onClose,
  title,
  body,
  labelledBy = "alert-modal-title",
  variant = "warning",
  icon,
  iconBg,
  cta,
  secondaryCta,
}) => {
  const { t } = useTranslation();
  const isSuccess = variant === "success";

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      closeOnOverlayClick={false}
      labelledBy={labelledBy}
    >
      <div className="centered-block-lg">
        <div className={iconBg ?? (isSuccess ? "icon-badge-lg-emerald" : "icon-badge-lg-red")}>
          {icon ?? (isSuccess ? (
            <Check size={26} className="text-emerald-300" />
          ) : (
            <AlertTriangle size={26} className="text-red-300" />
          ))}
        </div>
        <div className="space-y-2">
          <h2 id={labelledBy} className="section-title">
            {title}
          </h2>
          <p className="text-white/80 text-sm leading-relaxed">{body}</p>
        </div>
        <div className="flex flex-col w-full gap-3 mt-2">
          {cta !== null && (
            <button
              onClick={cta ? cta.onClick : onClose}
              disabled={cta?.disabled}
              className="cta-btn-primary min-h-11 disabled:opacity-50"
            >
              {cta ? cta.label : t("gotIt")}
            </button>
          )}
          {secondaryCta && (
            <button
              onClick={secondaryCta.onClick}
              className="min-h-11 w-full rounded-2xl bg-transparent py-4 text-xs font-bold uppercase tracking-widest text-white/80 transition-all hover:bg-white/5 hover:text-white active:scale-95"
            >
              {secondaryCta.label}
            </button>
          )}
        </div>
      </div>
    </Modal>
  );
};
