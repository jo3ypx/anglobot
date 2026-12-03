/**
 * src/components/chat/assessment/shared/ui/UnsupportedExerciseNotice.tsx
 *
 * Aviso mostrado no lugar de um exercício cujo `exercise_type` não tem
 * componente. `tone="muted"` é o texto discreto do exame; `tone="warning"`
 * é a caixa âmbar com ícone do Progress Check.
 */
import React from "react";
import { AlertTriangle } from "lucide-react";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";

/** O que o aviso precisa para se desenhar. */
interface UnsupportedExerciseNoticeProps {
  /** Tipo recebido do backend, mostrado no aviso. */
  exerciseType: string;
  /** Qual das duas formas usar: texto discreto ou caixa âmbar com ícone. */
  tone: "muted" | "warning";
}

/**
 * Escreve o texto traduzido de `exerciseTypeNotSupported` com o tipo recebido
 * no lugar do marcador {type}, numa das duas formas que `tone` escolhe.
 */
export const UnsupportedExerciseNotice: React.FC<UnsupportedExerciseNoticeProps> = ({
  exerciseType,
  tone,
}) => {
  const { t } = useTranslation();
  const text = t("exerciseTypeNotSupported").replace("{type}", exerciseType);

  if (tone === "muted") {
    return <p className="text-white/80 text-sm italic">{text}</p>;
  }
  return (
    <div className="flex items-center gap-2 px-4 py-3 rounded-2xl bg-amber-500/10 border border-amber-400/30 text-amber-200 text-sm">
      <AlertTriangle size={16} className="shrink-0" />
      {text}
    </div>
  );
};
