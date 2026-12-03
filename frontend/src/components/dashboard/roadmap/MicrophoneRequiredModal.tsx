/**
 * src/components/dashboard/roadmap/MicrophoneRequiredModal.tsx
 *
 * Modal mostrado quando a verificação do microfone falha antes de começar
 * uma avaliação, com o texto do problema encontrado: browser que não consegue
 * gravar, nenhum microfone ligado, ou permissão recusada. Só fecha no X; a
 * avaliação não começa sem microfone.
 */
import React, { useRef } from "react";
import { MicOff, X } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { useModalTransition } from "../../../hooks/ui/useModalTransition";
import type { MicrophoneProblem } from "../../../hooks/dashboard/roadmap/useMicrophoneCheck";
import { useDialogFocus } from "../../../hooks/ui/useDialogFocus";

/** Chave de tradução do texto de cada problema. */
const PROBLEM_BODY_KEYS: Record<MicrophoneProblem, string> = {
  unsupported: "microphoneUnsupportedBody",
  notFound: "microphoneNotFoundBody",
  denied: "microphoneDeniedBody",
};

/** Props do `MicrophoneRequiredModal`. */
interface MicrophoneRequiredModalProps {
  /** Modal visível. */
  isOpen: boolean;
  /** Fecha o modal. */
  onClose: () => void;
  /** id do título, para `aria-labelledby`. */
  titleId: string;
  /** Problema encontrado pela verificação; decide o texto. */
  problem: MicrophoneProblem;
}

/**
 * Diálogo que explica porque é que a avaliação não pode começar sem
 * microfone, com o texto do problema encontrado. Prende o foco e fecha no Esc.
 */
export const MicrophoneRequiredModal: React.FC<MicrophoneRequiredModalProps> = ({
  isOpen,
  onClose,
  titleId,
  problem,
}) => {
  const { t } = useTranslation();
  const transition = useModalTransition(isOpen, 200);
  // O foco entra no diálogo, fica lá e volta a quem o abriu; Esc fecha.
  const dialogRef = useRef<HTMLDivElement>(null);
  useDialogFocus(dialogRef, isOpen, onClose);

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
        className={`relative w-full max-w-lg bg-[#1A1C26] border border-red-500/30 rounded-[2.5rem] p-10 text-center shadow-2xl ${
          transition.isClosing
            ? "animate-out zoom-out fade-out duration-200"
            : "animate-in zoom-in fade-in duration-300"
        }`}
      >
        <button
          onClick={onClose}
          aria-label={t("close")}
          className="absolute top-5 right-5 flex h-11 w-11 items-center justify-center rounded-xl border border-white/40 text-white/80 hover:text-white hover:bg-white/10 transition-colors"
        >
          <X size={22} aria-hidden="true" />
        </button>
        <div className="icon-badge-lg-red mx-auto mb-6">
          <MicOff size={28} className="text-red-200" aria-hidden="true" />
        </div>
        <h3
          id={titleId}
          className="section-title mb-3"
        >
          {t("microphoneRequiredTitle")}
        </h3>
        <p className="text-white/80 text-base leading-relaxed max-w-sm mx-auto">
          {t(PROBLEM_BODY_KEYS[problem])}
        </p>
      </div>
    </div>
  );
};
