// src/components/chat/assessment/shared/ui/OptionButton.tsx
//
// Botão de opção (letra e texto) dos exercícios de escolha múltipla do exame
// e do Progress Check. A opção escolhida anuncia-se (`aria-pressed`); o texto
// está em inglês (`lang="en"`).

/**
 * Botão de largura total com a letra num círculo à esquerda e o texto da
 * opção à direita. O círculo está escondido da leitura e a letra é repetida
 * num elemento só para leitores de ecrã, colado ao texto ("a. …"), para não
 * ser lida duas vezes solta.
 */
export const OptionButton: React.FC<{
  /** Chave da resposta, "{exercise_number}-{número da pergunta}", montada por quem usa o componente. */
  questionKey: string;
  /** Letra da opção ("a", "b", …), mostrada no círculo. */
  optionKey: string;
  /** Texto da opção, em inglês. */
  optionText: string;
  /** Esta é a opção escolhida. */
  selected: boolean;
  /** Chamado ao carregar, com a chave da resposta e a letra da opção. */
  onSelect: (q: string, key: string) => void;
}> = ({ questionKey, optionKey, optionText, selected, onSelect }) => (
  <button
    type="button"
    onClick={() => onSelect(questionKey, optionKey)}
    aria-pressed={selected}
    className={`w-full text-left px-5 py-3 rounded-xl border transition-all active:scale-[0.98] flex items-center gap-3 text-lg font-medium ${
      selected
        ? "bg-indigo-500/30 border-indigo-400/60 text-white"
        : "bg-white/5 border-white/40 text-white/80 hover:bg-white/10 hover:border-white/40 hover:text-white"
    }`}
  >
    <span
      className={`w-7 h-7 rounded-full border-2 flex items-center justify-center text-xs font-black shrink-0 transition-all ${
        selected
          ? "bg-indigo-700 border-indigo-400 text-white"
          : "bg-transparent border-white/20 text-white/80"
      }`}
      aria-hidden="true"
    >
      {optionKey}
    </span>
    <span lang="en"><span className="sr-only">{optionKey}. </span>{optionText}</span>
  </button>
);
