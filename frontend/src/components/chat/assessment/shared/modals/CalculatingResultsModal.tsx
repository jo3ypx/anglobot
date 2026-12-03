/**
 * src/components/chat/assessment/shared/modals/CalculatingResultsModal.tsx
 *
 * Modal de espera mostrado enquanto o resultado final é calculado (exame de
 * nível e placement). Não fecha pelo overlay.
 */
import React from "react";
import { Loader2 } from "lucide-react";
import { Modal } from "../../../../common/Modal";

/** O que o modal precisa para se desenhar. */
interface CalculatingResultsModalProps {
  /** O modal está à vista. */
  isOpen: boolean;
  /** Título, já traduzido. */
  title: string;
  /** Texto por baixo do título, já traduzido. */
  subtitle: string;
}

/**
 * Roda de carregamento, título e subtítulo, sem qualquer botão: só fecha
 * quando quem o abriu puser `isOpen` a false. O título é o elemento que dá
 * nome ao diálogo para os leitores de ecrã.
 */
export const CalculatingResultsModal: React.FC<CalculatingResultsModalProps> = ({
  isOpen,
  title,
  subtitle,
}) => (
  <Modal
    isOpen={isOpen}
    closeOnOverlayClick={false}
    labelledBy="calculating-modal-title"
  >
    {/* `min-h-full` com o `justify-center`: o bloco fica no meio da altura do
        diálogo, como o ecrã de carregamento das outras esperas da app
        (common/Modal.tsx: ModalLoader), e não encostado ao topo com o resto
        vazio por baixo. */}
    <div className="flex min-h-full flex-col items-center justify-center gap-6 text-center py-4">
      <div className="w-20 h-20 bg-indigo-500/10 border border-indigo-500/20 rounded-[2rem] flex items-center justify-center">
        <Loader2 size={40} className="text-indigo-300 animate-spin" />
      </div>
      <div>
        <p
          id="calculating-modal-title"
          className="text-white font-black text-xl italic uppercase tracking-tight"
        >
          {title}
        </p>
        <p className="text-white/80 text-base font-medium italic mt-2">
          {subtitle}
        </p>
      </div>
    </div>
  </Modal>
);
