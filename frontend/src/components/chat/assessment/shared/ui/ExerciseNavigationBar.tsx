/**
 * src/components/chat/assessment/shared/ui/ExerciseNavigationBar.tsx
 *
 * Rodapé de navegação dos exercícios do exame e do Progress Check: botão
 * para o exercício anterior (a partir do segundo) e, à direita, botão para
 * o exercício seguinte ou, no último, botão para terminar o módulo.
 */
import React from "react";

/** O que o rodapé precisa para se desenhar. */
interface ExerciseNavigationBarProps {
  /** Rótulo dos botões de exercício (ex.: "Exercise"). */
  exerciseLabel: string;
  /** Texto do botão de terminar o módulo, sem a seta. */
  finishLabel: string;
  /** Índice do exercício actual, a partir de 0. */
  currentIndex: number;
  /** true no último exercício do módulo. */
  isLast: boolean;
  /** Vai para o exercício anterior. */
  onPrevious: () => void;
  /** Vai para o exercício seguinte. */
  onNext: () => void;
  /** Termina o módulo; só chega a ser chamado no último exercício. */
  onFinish: () => void;
}

/**
 * Os botões trazem o número do exercício, contado a partir de 1: o da
 * esquerda mostra `currentIndex` (o anterior) e o da direita
 * `currentIndex + 2` (o seguinte). No primeiro exercício, o lugar da esquerda
 * fica com um elemento vazio, para o botão da direita não mudar de sítio.
 */
export const ExerciseNavigationBar: React.FC<ExerciseNavigationBarProps> = ({
  exerciseLabel,
  finishLabel,
  currentIndex,
  isLast,
  onPrevious,
  onNext,
  onFinish,
}) => (
  <div className="shrink-0 border-t border-white/5 px-4 pb-4 pt-3 flex items-center justify-between gap-4">
    {currentIndex !== 0 ? (
      <button
        onClick={onPrevious}
        className="px-10 py-4 rounded-2xl bg-white/5 hover:bg-white/10 text-white/80 hover:text-white font-bold text-xs uppercase tracking-widest transition-all active:scale-95"
      >
        ← {exerciseLabel} {currentIndex}
      </button>
    ) : (
      <div />
    )}

    {isLast ? (
      <button
        onClick={onFinish}
        className="px-10 py-4 rounded-2xl bg-amber-800 hover:bg-amber-400 text-white font-black text-xs uppercase tracking-widest active:scale-95 transition-all"
      >
        {finishLabel} →
      </button>
    ) : (
      <button
        onClick={onNext}
        className="px-10 py-4 rounded-2xl bg-indigo-700 hover:bg-indigo-800 text-white font-black text-xs uppercase tracking-widest active:scale-95 transition-all"
      >
        {exerciseLabel} {currentIndex + 2} →
      </button>
    )}
  </div>
);
