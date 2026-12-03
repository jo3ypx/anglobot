/**
 * src/components/chat/assessment/shared/ui/ExerciseWithProgress.tsx
 *
 * Área do exercício actual no exame, no Progress Check e no teste de
 * nivelamento: cabeçalho "Exercise N of M" (ou "Question N", com `labelKey` e
 * `hideTotal`) seguido do exercício.
 *
 * Ao mostrar um exercício (o primeiro ou outro, com Next/Previous), a área de
 * scroll volta ao início dele e o foco passa para o cabeçalho. Sem isso, o
 * exercício novo abre com o scroll do anterior e as instruções e o leitor de
 * áudio podem ficar acima do ecrã; o foco no cabeçalho também diz aos leitores
 * de ecrã que o exercício mudou.
 */
import React, { useEffect, useRef } from "react";
import { ExerciseProgressHeader } from "./ExerciseProgressHeader";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";
import { scrollElementIntoContainer } from "../../../../../lib/scrollInContainer";

/** O que a área do exercício precisa para se desenhar. */
interface ExerciseWithProgressProps {
  /** Índice do exercício actual, a partir de 0. */
  currentIndex: number;
  /** Número total de exercícios do módulo (barras do cabeçalho). */
  total: number;
  /** Rótulo antes do número; por omissão "Exercise". */
  labelKey?: string;
  /** Esconde o total no texto do cabeçalho (ver ExerciseProgressHeader). */
  hideTotal?: boolean;
  /** Componente do exercício. */
  children: React.ReactNode;
}

/**
 * O contentor é focável por código mas não pelo Tab (`tabIndex={-1}`) e não
 * mostra contorno ao receber o foco. Mudar de `currentIndex` leva-o ao topo
 * da área de scroll e dá-lhe o foco sem um segundo salto.
 */
export const ExerciseWithProgress: React.FC<ExerciseWithProgressProps> = ({
  currentIndex,
  total,
  labelKey = "exerciseLabel",
  hideTotal = false,
  children,
}) => {
  const { t } = useTranslation();
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    scrollElementIntoContainer(root, { block: "start", behavior: "auto", margin: 0 });
    root.focus({ preventScroll: true });
  }, [currentIndex]);

  return (
    <div
      ref={rootRef}
      tabIndex={-1}
      className="space-y-6 animate-in fade-in duration-300 scroll-mt-2 focus:outline-none"
    >
      <ExerciseProgressHeader
        label={t(labelKey)}
        ofLabel={t("ofCount")}
        currentIndex={currentIndex}
        total={total}
        hideTotal={hideTotal}
      />

      {children}
    </div>
  );
};
