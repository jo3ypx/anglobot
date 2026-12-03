/**
 * src/components/dashboard/practice/bank/WordBox.tsx
 *
 * Caixa de palavras dos exercícios do banco do Practice, partilhada pelo
 * gap_word_box (a palavra vai directa para a lacuna) e pelo gap_verb_box (o
 * verbo é escolhido para a frase e o aluno escreve a forma). Fica presa ao topo
 * da área de scroll enquanto o exercício está à vista, excepto com
 * `sticky={false}` (parte de caixa de um listening, onde o leitor de áudio já
 * ocupa o topo: duas barras presas ficariam uma por cima da outra).
 *
 * Quem usa a caixa decide o rótulo, quais as palavras já usadas (riscadas) e
 * quando cada uma pode ser tocada.
 */
import React from "react";
import { StickyExerciseBar } from "../../../chat/assessment/shared/ui/StickyExerciseBar";

/** O que a caixa precisa para se desenhar. */
interface WordBoxProps {
  /** Rótulo já traduzido ("Palavras", "Verbos"). */
  label: string;
  /** Palavras da caixa, pela ordem do livro; cada uma é a chave do seu botão. */
  words: string[];
  /** Palavra já colocada ou do exemplo: fica riscada. */
  isUsed: (word: string) => boolean;
  /** Palavra que não pode ser tocada agora (exemplo, sem destino activo, exercício acabado). */
  isDisabled: (word: string) => boolean;
  /** Chamado com a palavra tocada. */
  onSelect: (word: string) => void;
  /** false: a caixa fica no sítio, sem se prender ao topo. */
  sticky?: boolean;
}

/**
 * Rótulo por cima e as palavras em botões que passam para a linha seguinte
 * quando não cabem, marcados como inglês. Riscada e inactiva são estados
 * separados: uma palavra pode estar riscada e continuar a poder ser tocada.
 */
export const WordBox: React.FC<WordBoxProps> = ({ label, words, isUsed, isDisabled, onSelect, sticky = true }) => {
  const box = (
    <div className="rounded-2xl border border-white/10 bg-black/20 p-3">
      <p className="mb-2 text-xs font-black uppercase tracking-widest text-white/80">{label}</p>
      <div className="flex flex-wrap gap-2" lang="en">
        {words.map((word) => (
          <button
            key={word}
            type="button"
            disabled={isDisabled(word)}
            onClick={() => onSelect(word)}
            className={`min-h-11 rounded-lg border px-3 text-base font-medium transition-colors disabled:cursor-default ${
              isUsed(word) ? "border-white/40 text-white/80 line-through" : "border-white/40 bg-white/5 text-white hover:bg-white/10"
            }`}
          >
            {word}
          </button>
        ))}
      </div>
    </div>
  );
  return sticky ? <StickyExerciseBar>{box}</StickyExerciseBar> : box;
};
