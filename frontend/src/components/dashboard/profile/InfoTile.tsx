/**
 * src/components/dashboard/profile/InfoTile.tsx
 *
 * Um cartão de indicador do perfil com o ⓘ: carregar no ⓘ troca o
 * conteúdo do cartão — o ícone, o número e o rótulo — pela explicação do
 * número, no mesmo sítio. As duas faces estão sempre no DOM e a face escondida
 * fica `inert` e `aria-hidden`. A troca desvanece e sobe 4 px em cerca de
 * 200 ms (sem deslocação com *reduzir movimento*, pelo MotionConfig de
 * App.tsx) e o ⓘ roda e passa a ✕.
 *
 * A altura do cartão vem da face do número e de `min-h-48`, e não do texto da
 * explicação: essa é desenhada fora do fluxo, por cima da mesma área, e
 * ganha scroll próprio quando não cabe. Assim todos os cartões da linha têm o
 * mesmo tamanho, o número fica à mesma altura em todos, e nenhum é esticado
 * pela explicação mais comprida.
 *
 * A coluna do cartão é estreita: o texto fica alinhado à esquerda e sem
 * hifenização, e a barra de scroll é a fina (`tile-scrollbar`), porque a de
 * 22 px comia metade da largura útil.
 *
 * Esc fecha e devolve o foco ao botão. A explicação é anunciada ao abrir, por
 * uma região viva à parte (o texto visível está sempre no DOM e não seria
 * anunciado). Só um cartão fica aberto de cada vez: quem manda é o Profile.
 *
 * `InfoToggle` é o mesmo ⓘ ao lado do título de uma secção, com a explicação
 * numa linha por baixo. O `trailing` fica depois do ⓘ, para o contador de uma
 * secção poder encostar ao fim da linha sem afastar o botão do título.
 */
import React, { useRef } from "react";
import { motion } from "framer-motion";
import { Info, X } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";

/** Duração e curva das animações deste ficheiro (troca de face e rotação do ⓘ). */
const FADE = { duration: 0.2, ease: "easeOut" } as const;

/** O botão ⓘ/✕ que abre e fecha a explicação, partilhado pelas duas peças. */
const InfoButton: React.FC<{
  /** A explicação está aberta; o ícone passa a ✕ e roda 90°. */
  open: boolean;
  /** Nome do indicador, usado no rótulo lido pelo leitor de ecrã. */
  metric: string;
  /** Id do elemento da explicação, para o `aria-controls`. */
  panelId: string;
  /** Abre ou fecha a explicação. */
  onToggle: () => void;
  /** Referência ao próprio botão, para lhe devolver o foco ao fechar com Esc. */
  buttonRef: React.RefObject<HTMLButtonElement | null>;
  /** Classes extra de posicionamento. */
  className?: string;
}> = ({ open, metric, panelId, onToggle, buttonRef, className = "" }) => {
  const { t } = useTranslation();
  return (
    <button
      ref={buttonRef}
      type="button"
      onClick={onToggle}
      aria-expanded={open}
      aria-controls={panelId}
      aria-label={t(open ? "metricInfoClose" : "metricInfoOpen").replace("{metric}", metric)}
      className={`flex min-h-11 min-w-11 items-center justify-center rounded-full transition-colors hover:text-white focus-visible:text-white ${
        open ? "text-white" : "text-white/70"
      } ${className}`}
    >
      <motion.span animate={{ rotate: open ? 90 : 0 }} transition={FADE} className="flex" aria-hidden="true">
        {open ? <X size={16} /> : <Info size={16} />}
      </motion.span>
    </button>
  );
};

/**
 * Devolve o `onKeyDown` que fecha a explicação com Esc e devolve o foco ao
 * botão. O evento é travado para não chegar a um modal por cima.
 */
function useEscapeToClose(open: boolean, onToggle: () => void, buttonRef: React.RefObject<HTMLButtonElement | null>) {
  return (event: React.KeyboardEvent) => {
    if (open && event.key === "Escape") {
      event.stopPropagation();
      onToggle();
      buttonRef.current?.focus();
    }
  };
}

/** O cartão de um indicador, com as duas faces sobrepostas na mesma célula. */
export const InfoTile: React.FC<{
  /** Identificador do indicador; entra no id do elemento da explicação. */
  id: string;
  /** Ícone da face do número. */
  icon: React.ReactNode;
  /** O número em si. */
  value: React.ReactNode;
  /** Nome do indicador, por baixo do número e no topo da explicação. */
  label: string;
  /** Texto da explicação. */
  info: string;
  /** A face da explicação está à vista. */
  open: boolean;
  /** Troca de face. */
  onToggle: () => void;
}> = ({ id, icon, value, label, info, open, onToggle }) => {
  /** O botão ⓘ, para lhe devolver o foco ao fechar com Esc. */
  const buttonRef = useRef<HTMLButtonElement>(null);
  /** Id do elemento da explicação. */
  const panelId = `metric-info-${id}`;
  const onKeyDown = useEscapeToClose(open, onToggle, buttonRef);

  return (
    <div className="profile-tile group justify-center" onKeyDown={onKeyDown}>
      {/* O botão tem a sua própria linha, e não fica sobreposto ao conteúdo:
          sobre a área da explicação passaria a apanhar-lhe os cliques, e a
          barra de scroll dela, de 22 px, ficaria por baixo do ✕. As margens
          negativas recuperam o espaço do padding do cartão. */}
      <div className="-mb-2 -mr-2 -mt-2 flex w-full justify-end">
        <InfoButton
          open={open}
          metric={label}
          panelId={panelId}
          onToggle={onToggle}
          buttonRef={buttonRef}
        />
      </div>
      <div className="relative grid min-h-48 w-full place-items-center">
        <motion.div
          className="col-start-1 row-start-1 flex flex-col items-center gap-4"
          animate={{ opacity: open ? 0 : 1, y: open ? -4 : 0 }}
          transition={FADE}
          aria-hidden={open}
          inert={open}
        >
          {icon}
          <div className="text-center">
            <div className="text-3xl md:text-4xl font-black italic">{value}</div>
            <div className="text-xs text-gray-300 uppercase font-black tracking-widest mt-1">{label}</div>
          </div>
        </motion.div>
        <motion.div
          id={panelId}
          className="tile-scrollbar absolute inset-0 overflow-y-auto pr-2 text-sm leading-relaxed text-white/90"
          initial={false}
          animate={{ opacity: open ? 1 : 0, y: open ? 0 : 4 }}
          transition={FADE}
          aria-hidden={!open}
          inert={!open}
        >
          {/* Centrado enquanto couber, e a começar no topo quando não couber:
              é o que `min-h-full` com `justify-center` dá, sem cortar a
              primeira linha de um texto que passe a altura do cartão. */}
          <div className="flex min-h-full flex-col justify-center">
            <p className="mb-1 text-center text-xs font-black uppercase tracking-widest text-gray-300">
              {label}
            </p>
            <p>{info}</p>
          </div>
        </motion.div>
      </div>
      <span className="sr-only" aria-live="polite">
        {open ? info : ""}
      </span>
    </div>
  );
};

/**
 * O mesmo ⓘ ao lado do título de uma secção: o título fica onde está e a
 * explicação abre numa linha por baixo.
 */
export const InfoToggle: React.FC<{
  /** Identificador da secção; entra no id do elemento da explicação. */
  id: string;
  /** Nome da secção, usado no rótulo lido pelo leitor de ecrã. */
  metric: string;
  /** Texto da explicação. */
  info: string;
  /** A explicação está aberta. */
  open: boolean;
  /** Abre ou fecha a explicação. */
  onToggle: () => void;
  /** O título da secção, desenhado à esquerda do botão. */
  children: React.ReactNode;
  /** O que fica à direita do botão, encostado ao fim da linha (o contador). */
  trailing?: React.ReactNode;
}> = ({ id, metric, info, open, onToggle, children, trailing }) => {
  /** O botão ⓘ, para lhe devolver o foco ao fechar com Esc. */
  const buttonRef = useRef<HTMLButtonElement>(null);
  /** Id do elemento da explicação. */
  const panelId = `metric-info-${id}`;
  const onKeyDown = useEscapeToClose(open, onToggle, buttonRef);
  return (
    <div className="space-y-2" onKeyDown={onKeyDown}>
      <div className="flex items-center gap-3">
        {children}
        <InfoButton open={open} metric={metric} panelId={panelId} onToggle={onToggle} buttonRef={buttonRef} />
        {trailing}
      </div>
      <motion.p
        id={panelId}
        initial={false}
        animate={{ opacity: open ? 1 : 0, height: open ? "auto" : 0 }}
        transition={FADE}
        className="overflow-hidden text-sm leading-relaxed text-white/90"
        aria-hidden={!open}
      >
        {info}
      </motion.p>
      <span className="sr-only" aria-live="polite">
        {open ? info : ""}
      </span>
    </div>
  );
};
