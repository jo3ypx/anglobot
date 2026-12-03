/**
 * src/components/chat/assessment/shared/ui/ExerciseProgressHeader.tsx
 *
 * Cabeçalho dos exercícios do exame, do Progress Check e do teste de
 * nivelamento: "<rótulo> N of M" e uma barra por exercício (concluído, actual
 * ou por fazer), ou só "<rótulo> N" e uma barra por exercício já visto, com
 * `hideTotal`.
 */
import React from "react";

/** O que o cabeçalho precisa para se desenhar. */
interface ExerciseProgressHeaderProps {
  /** Rótulo antes do número (ex.: "Exercise"). */
  label: string;
  /** Palavra entre o número actual e o total (ex.: "of"). */
  ofLabel: string;
  /** Índice do exercício actual, a partir de 0. */
  currentIndex: number;
  /** Número de barras a desenhar. */
  total: number;
  /**
   * Esconde o total, no texto e nas barras: o texto fica "Question 3" em vez
   * de "Question 3 of 18", e desenham-se as barras dos exercícios já vistos
   * em vez das `total`. Para o teste de nivelamento, que é adaptativo: o
   * número de perguntas não é conhecido no início — termina entre as 12 e as
   * 18, conforme a precisão —, e dezoito barras no ecrã revelam o máximo a
   * quem as conte, que é o mesmo que prometê-lo.
   */
  hideTotal?: boolean;
}

/**
 * O texto conta a partir de 1 (`currentIndex + 1`). Desenha `total` barras:
 * verdes as que ficaram para trás, índigo a do exercício actual, e apagadas
 * as que faltam. Com `hideTotal` desenha só até à barra actual, que cresce a
 * cada exercício e não deixa contar quantos faltam.
 */
export const ExerciseProgressHeader: React.FC<ExerciseProgressHeaderProps> = ({
  label,
  ofLabel,
  currentIndex,
  total,
  hideTotal = false,
}) => (
  <div className="flex items-center justify-between text-xs text-indigo-300 font-black uppercase tracking-widest px-1">
    <span>
      {label} {currentIndex + 1}
      {hideTotal ? "" : ` ${ofLabel} ${total}`}
    </span>
    <div className="flex gap-1">
      {Array.from({ length: hideTotal ? currentIndex + 1 : total }).map((_, i) => (
        <div
          key={i}
          className={`h-1 w-6 rounded-full transition-all ${
            i < currentIndex
              ? "bg-emerald-500"
              : i === currentIndex
                ? "bg-indigo-400"
                : "bg-white/10"
          }`}
        />
      ))}
    </div>
  </div>
);
