// src/components/chat/assessment/shared/ui/InlineGapInput.tsx
//
// Lacuna escrita embutida numa frase ou num texto: a linha sublinhada onde o
// aluno escreve. Partilhada pelo exame (KeyWordTransformation, GappedText,
// SentenceCompletion) e pelo banco do Practice (key word transformation,
// formação de palavras, gapped sentences e a parte escrita do listening), para
// a lacuna ser a mesma em todo o lado.
//
// O texto da lacuna tem o tamanho da frase à volta, e o foco pelo teclado tem
// contorno visível e não só a cor da linha (WCAG 2.4.13). A altura mínima são
// os 44 px do alvo de toque (WCAG 2.5.5).
//
// `result` só existe no Practice, depois da correcção: a lacuna fica verde ou
// vermelha, como as outras caixas do banco.

/**
 * Campo controlado de uma linha, desenhado como um sublinhado no meio do
 * texto. As cores seguem, por esta ordem: certa, errada, preenchida por
 * responder, vazia. A correcção automática, a maiúscula automática e o
 * corrector ortográfico do browser ficam desligados, para não alterarem a
 * resposta do aluno.
 */
export const InlineGapInput: React.FC<{
  /** Texto escrito na lacuna. */
  value: string;
  /** Chamado a cada alteração do texto. */
  onChange: (value: string) => void;
  /** Nome acessível da lacuna, já traduzido. */
  ariaLabel: string;
  /** A lacuna já não se pode alterar. */
  disabled?: boolean;
  /** Estado da correcção (Practice): null antes de corrigir. */
  result?: "correct" | "wrong" | null;
  /** Largura mínima (classe Tailwind). */
  minWidth?: string;
}> = ({ value, onChange, ariaLabel, disabled, result = null, minWidth = "min-w-[9rem]" }) => {
  const state =
    result === "correct"
      ? "border-emerald-300 bg-emerald-800 font-bold text-white"
      : result === "wrong"
        ? "border-red-300 bg-red-800 font-bold text-white"
        : value
          ? "border-indigo-300 bg-indigo-500/20 font-bold text-indigo-100"
          : "border-white/60 bg-white/10 text-white focus:border-indigo-300";
  return (
    <input
      type="text"
      value={value}
      disabled={disabled}
      onChange={(event) => onChange(event.target.value)}
      aria-label={ariaLabel}
      autoCapitalize="off"
      autoCorrect="off"
      spellCheck={false}
      className={`inline-block min-h-11 ${minWidth} max-w-full border-b-2 px-2 py-0.5 align-baseline text-[length:inherit] leading-normal outline-none transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-200 disabled:cursor-default ${state}`}
    />
  );
};
