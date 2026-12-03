// src/components/chat/assessment/shared/ui/TextAnswerInput.tsx
//
// Campo de texto de uma linha para respostas escritas, com uma marca de visto
// à direita assim que tem conteúdo.
//
// Quem o importa, hoje, é só o Progress Check: KeyWordTransformation e
// LetterCompletion (progress_check/exercises/reading_use_of_english/),
// SentenceMechanics (progress_check/exercises/writing/) e SentenceCompletion
// (progress_check/exercises/listening/). Os exercícios de escrita do exame
// usam campos próprios.

import { Check } from "lucide-react";

/**
 * Campo controlado: o texto vem de `value` e cada tecla chama `onChange`. O
 * visto verde aparece assim que `value` deixa de estar vazio, e é só um sinal
 * de campo preenchido — não diz nada sobre a resposta estar certa.
 */
export const TextAnswerInput: React.FC<{
  value: string;
  onChange: (val: string) => void;
  placeholder?: string;
  /** Nome acessível do campo (ex.: "Resposta à pergunta 3"). */
  ariaLabel?: string;
}> = ({ value, onChange, placeholder, ariaLabel }) => (
  <div className="relative">
    <input
      type="text"
      value={value}
      onChange={(e) => onChange(e.target.value)}
      placeholder={placeholder}
      aria-label={ariaLabel}
      className="w-full bg-white/5 border border-white/40 rounded-xl px-4 py-2.5 text-white text-lg outline-none focus:border-indigo-400/60 transition-colors placeholder:text-white/80 placeholder:italic"
    />
    {value && (
      <Check size={18} className="absolute right-3 top-1/2 -translate-y-1/2 text-emerald-200" />
    )}
  </div>
);
