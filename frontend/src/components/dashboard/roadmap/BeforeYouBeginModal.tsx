/**
 * src/components/dashboard/roadmap/BeforeYouBeginModal.tsx
 *
 * Modal "Before You Begin" do exame de nível e do Progress Check: duração
 * estimada, regras da avaliação, botão para começar (desactivado durante a
 * verificação do microfone) e botão para voltar.
 */
import React, { useRef } from "react";
import { Clock } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { useModalTransition } from "../../../hooks/ui/useModalTransition";
import { useDialogFocus } from "../../../hooks/ui/useDialogFocus";

/** Classes de cada cor do modal: indigo no Progress Check, âmbar no exame. */
const ACCENT_CLASSES = {
  indigo: {
    dialogBorder: "border-indigo-500/30",
    iconWrap: "icon-badge-lg",
    startButton: "cta-btn-primary",
    backButton:
      "w-full py-3 text-white/80 font-bold text-xs uppercase tracking-widest hover:text-white/80 transition-colors",
  },
  amber: {
    dialogBorder: "border-amber-500/30",
    iconWrap: "warning-icon-wrap",
    startButton:
      "w-full py-4 bg-amber-800 text-white font-black rounded-2xl uppercase text-xs tracking-widest hover:bg-amber-400 active:scale-95 transition-all disabled:opacity-50 disabled:pointer-events-none",
    backButton:
      "w-full py-4 bg-white/5 text-white/80 font-bold rounded-2xl uppercase text-xs tracking-widest hover:bg-white/10 transition-all",
  },
} as const;

/** Props do `BeforeYouBeginModal`. */
interface BeforeYouBeginModalProps {
  /** Modal visível. */
  isOpen: boolean;
  /** Cor do modal, escolhida em `ACCENT_CLASSES`. */
  accent: keyof typeof ACCENT_CLASSES;
  /** id do título, para `aria-labelledby`. */
  titleId: string;
  /** Ícone mostrado acima do título. */
  icon: React.ReactNode;
  /** Duração estimada já formatada. */
  durationLabel: string;
  /** Regras da avaliação, já traduzidas. */
  rules: string[];
  /** Texto do botão de começar. */
  startLabel: string;
  /** true enquanto se verifica o microfone; desactiva o botão para começar. */
  checkingMicrophone: boolean;
  /** Começa a avaliação. */
  onStart: () => void;
  /** Fecha o modal sem começar. */
  onBack: () => void;
}

/**
 * Desenha o ícone, o título, a duração estimada, a lista de regras e os dois
 * botões, com as cores do `accent`.
 */
export const BeforeYouBeginModal: React.FC<BeforeYouBeginModalProps> = ({
  isOpen,
  accent,
  titleId,
  icon,
  durationLabel,
  rules,
  startLabel,
  checkingMicrophone,
  onStart,
  onBack,
}) => {
  const { t } = useTranslation();
  const transition = useModalTransition(isOpen, 200);
  // O foco entra no diálogo, fica lá e volta a quem o abriu; Esc fecha.
  const dialogRef = useRef<HTMLDivElement>(null);
  useDialogFocus(dialogRef, isOpen, onBack);
  const classes = ACCENT_CLASSES[accent];

  if (!transition.shouldRender) return null;

  return (
    <div
      className={`modal-overlay z-[100] p-6 bg-black/80 ${
        transition.isClosing
          ? "animate-out fade-out duration-200"
          : "animate-in fade-in duration-200"
      }`}
    >
      <div
        ref={dialogRef}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className={`w-full max-w-lg bg-[#1A1C26] border ${classes.dialogBorder} rounded-[2.5rem] p-10 text-center shadow-2xl ${
          transition.isClosing
            ? "animate-out zoom-out fade-out duration-200"
            : "animate-in zoom-in fade-in duration-300"
        }`}
      >
        <div className={`${classes.iconWrap} mx-auto mb-6`}>
          {icon}
        </div>
        <h3
          id={titleId}
          className="section-title mb-3"
        >
          {t("beforeYouBegin")}
        </h3>
        <div className="card-eyebrow-badge">
          <Clock size={14} />
          {t("estimatedDuration")}: {durationLabel}
        </div>
        <ul className="card-feature-list custom-scrollbar">
          {rules.map((item, i) => (
            <li
              key={i}
              className="card-feature-item"
            >
              <span className="card-feature-icon">
                •
              </span>
              <span>{item}</span>
            </li>
          ))}
        </ul>
        <div className="flex flex-col gap-3">
          <button
            onClick={onStart}
            disabled={checkingMicrophone}
            className={classes.startButton}
          >
            {checkingMicrophone
              ? t("checkingMicrophone")
              : startLabel}
          </button>
          <button
            onClick={onBack}
            className={classes.backButton}
          >
            {t("notYetGoBack")}
          </button>
        </div>
      </div>
    </div>
  );
};
