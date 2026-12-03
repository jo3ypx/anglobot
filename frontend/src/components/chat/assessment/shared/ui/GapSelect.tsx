/**
 * src/components/chat/assessment/shared/ui/GapSelect.tsx
 *
 * Selector de resposta dentro de uma lacuna do texto: o aluno escolhe a opção
 * no próprio sítio da lacuna, com a frase à volta à vista, em vez de ir a uma
 * lista de opções noutro ponto da página.
 *
 * É um <select> nativo. O teclado e os leitores de ecrã funcionam sem código
 * extra, e no telemóvel abre o selector do sistema com o texto completo de
 * cada opção. Fechado, mostra só o início da opção escolhida.
 */
import React from "react";

/** Uma opção da lista. */
export interface GapSelectOption {
  /** Valor guardado como resposta quando esta opção é escolhida. */
  value: string;
  /** Texto mostrado na lista. */
  label: string;
  /** A opção aparece na lista mas não se pode escolher. */
  disabled?: boolean;
}

/** O que o selector precisa para se desenhar. */
interface GapSelectProps {
  /** Valor escolhido; "" quando ainda não há resposta. */
  value: string;
  /** Chamado com o valor da opção escolhida. */
  onChange: (value: string) => void;
  /** Opções da lacuna, pela ordem em que aparecem. */
  options: GapSelectOption[];
  /** Nome acessível (ex.: "Resposta à pergunta 3"). */
  ariaLabel: string;
  /** Texto da opção vazia, mostrado antes de haver resposta. */
  placeholder: string;
  /** Largura máxima do campo fechado. */
  maxWidthClass?: string;
}

/**
 * Campo controlado. A primeira entrada é o texto de vazio, que não se pode
 * escolher de volta: uma vez respondida, a lacuna só troca de opção. Com
 * resposta, a moldura e o fundo ficam índigo; sem ela, neutros. O texto é
 * cortado com reticências quando não cabe na largura do campo fechado.
 */
export const GapSelect: React.FC<GapSelectProps> = ({
  value,
  onChange,
  options,
  ariaLabel,
  placeholder,
  maxWidthClass = "max-w-[12rem]",
}) => {
  const filled = value !== "";
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      aria-label={ariaLabel}
      className={`inline-block min-h-11 ${maxWidthClass} truncate rounded-lg border-2 px-2 align-middle text-base outline-none transition-colors focus:border-indigo-300 [&>option]:bg-slate-900 [&>option]:text-white ${
        filled
          ? "border-indigo-400/70 bg-indigo-500/20 font-bold text-indigo-100"
          : "border-white/40 bg-white/10 text-white"
      }`}
    >
      <option value="" disabled>
        {placeholder}
      </option>
      {options.map((o) => (
        <option key={o.value} value={o.value} disabled={o.disabled}>
          {o.label}
        </option>
      ))}
    </select>
  );
};
