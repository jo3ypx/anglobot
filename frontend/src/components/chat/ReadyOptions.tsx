/**
 * src/components/chat/ReadyOptions.tsx
 *
 * Par de botões mostrado no chat antes de começar uma lição, o placement,
 * um módulo do exame ou um módulo do Progress Check: um para começar e
 * outro para pedir mais tempo.
 *
 * Depois do clique, os dois botões ficam desactivados e o escolhido fica
 * destacado até `selectedOption` voltar a null.
 */
import React from "react";

/** Opção escolhida: começar ou pedir mais tempo. */
export type ReadyOption = "ready" | "more_time";

/** Classes do botão de começar e do seu destaque, por cor. */
const READY_BUTTON_CLASSES = {
  indigo: {
    base: "w-full px-8 py-4 rounded-full bg-indigo-500/20 border border-indigo-500/40 hover:bg-indigo-700 text-white font-black tracking-wide transition-all active:scale-95 text-sm uppercase italic shadow-lg disabled:active:scale-100",
    selected: "ring-4 ring-indigo-300/70",
  },
  amber: {
    base: "w-full px-8 py-4 rounded-full bg-amber-500/20 border border-amber-500/40 hover:bg-amber-800 text-white font-black tracking-wide transition-all active:scale-95 text-sm uppercase italic shadow-lg disabled:active:scale-100",
    selected: "ring-4 ring-amber-300/70",
  },
} as const;

/** Classes do botão de pedir mais tempo. */
const MORE_TIME_BUTTON_CLASSES =
  "w-full px-8 py-4 rounded-full bg-white/5 border border-white/10 hover:bg-white/10 text-white/80 hover:text-white font-bold transition-all active:scale-95 text-sm uppercase italic disabled:active:scale-100";

/** Props do `ReadyOptions`. */
interface ReadyOptionsProps {
  /** Cor do botão de começar: "indigo" (lição e placement) ou "amber" (exame e Progress Check). */
  variant: keyof typeof READY_BUTTON_CLASSES;
  /** Texto do botão de começar. */
  readyLabel: string;
  /** Texto do botão de pedir mais tempo. */
  moreTimeLabel: string;
  /** Opção já escolhida; null enquanto nenhuma foi escolhida. */
  selectedOption: ReadyOption | null;
  /** Chamado com a opção clicada. */
  onSelect: (option: ReadyOption) => void;
}

/**
 * Desenha os dois botões. Depois de um ser clicado os dois ficam bloqueados: o
 * escolhido fica destacado e o outro esbatido.
 */
export const ReadyOptions: React.FC<ReadyOptionsProps> = ({
  variant,
  readyLabel,
  moreTimeLabel,
  selectedOption,
  onSelect,
}) => (
  <div className="flex flex-col items-center gap-3 w-full max-w-sm mx-auto p-4 animate-in fade-in slide-in-from-bottom-2 duration-500">
    <button
      onClick={() => onSelect("ready")}
      disabled={selectedOption !== null}
      className={`min-h-11 min-w-11 ${READY_BUTTON_CLASSES[variant].base} ${
        selectedOption === "ready"
          ? READY_BUTTON_CLASSES[variant].selected
          : selectedOption === "more_time"
            ? "opacity-40"
            : ""
      }`}
    >
      {readyLabel}
    </button>
    <button
      onClick={() => onSelect("more_time")}
      disabled={selectedOption !== null}
      className={`min-h-11 min-w-11 ${MORE_TIME_BUTTON_CLASSES} ${
        selectedOption === "more_time"
          ? "ring-4 ring-white/60 text-white"
          : selectedOption === "ready"
            ? "opacity-40"
            : ""
      }`}
    >
      {moreTimeLabel}
    </button>
  </div>
);
