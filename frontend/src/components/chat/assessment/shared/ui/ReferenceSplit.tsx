/**
 * src/components/chat/assessment/shared/ui/ReferenceSplit.tsx
 *
 * Layout de um exercício em que o aluno responde a partir de um material de
 * referência: o texto de um reading, as opções de um matching, o email e as
 * notas de um writing.
 *
 * - A partir de 1024 px (lg), referência e respostas ficam lado a lado; a
 *   coluna da referência fica presa ao topo e tem scroll próprio só quando não
 *   cabe no ecrã.
 * - `referenceSide="right"` põe a referência à direita e depois das respostas na
 *   ordem de leitura (ex.: um texto lacunado com a lista de frases ao lado).
 * - Abaixo disso, um interruptor preso ao topo troca entre as duas vistas, como
 *   nas lições. As duas ficam sempre montadas, por isso as respostas e o texto
 *   escrito não se perdem ao trocar.
 */
import React, { useState } from "react";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";

/** Vista visível nos ecrãs estreitos: a referência ou as respostas. */
type SplitView = "reference" | "main";

/** Props do `ReferenceSplit`. */
interface ReferenceSplitProps {
  /** Material de referência (coluna da esquerda no ecrã largo). */
  reference: React.ReactNode;
  /** Nome curto da vista da referência no interruptor (ex.: "Texto"). */
  referenceLabel: string;
  /** Nome curto da vista das respostas no interruptor (ex.: "Perguntas"). */
  mainLabel: string;
  /** Vista mostrada primeiro nos ecrãs estreitos. */
  defaultView?: SplitView;
  /** Lado da referência no ecrã largo (e posição na ordem de leitura). */
  referenceSide?: "left" | "right";
  /** Respostas (coluna da direita no ecrã largo). */
  children: React.ReactNode;
}

/**
 * Desenha as duas colunas no ecrã largo e, no estreito, o interruptor das
 * vistas com as duas sempre montadas.
 */
export const ReferenceSplit: React.FC<ReferenceSplitProps> = ({
  reference,
  referenceLabel,
  mainLabel,
  defaultView = "reference",
  referenceSide = "left",
  children,
}) => {
  const { t } = useTranslation();
  /** Vista escolhida no interruptor; só conta nos ecrãs estreitos. */
  const [view, setView] = useState<SplitView>(defaultView);

  /** Um dos dois botões do interruptor. */
  const option = (value: SplitView, label: string) => {
    /** Este botão é o da vista visível. */
    const selected = view === value;
    return (
      <button
        type="button"
        aria-pressed={selected}
        onClick={() => setView(value)}
        className={`min-h-11 truncate rounded-xl px-3 text-sm font-black uppercase tracking-wider transition-colors ${
          selected
            ? "border border-indigo-200/60 bg-indigo-700 text-white"
            : "border border-transparent text-white/90 hover:bg-white/10"
        }`}
      >
        {label}
      </button>
    );
  };

  const referenceSection = (
    <section
      key="reference"
      aria-label={referenceLabel}
      className={`${view === "reference" ? "block" : "hidden"} min-w-0 sticky-exercise-top lg:sticky lg:block lg:max-h-[calc(100dvh-15rem)] lg:overflow-y-auto lg:pr-2 custom-scrollbar`}
    >
      {reference}
    </section>
  );
  const mainSection = (
    <section
      key="main"
      aria-label={mainLabel}
      className={`${view === "main" ? "block" : "hidden"} min-w-0 lg:block`}
    >
      {children}
    </section>
  );
  const referenceFirst = referenceSide === "left";

  return (
    <div className="lg:grid lg:grid-cols-2 lg:items-start lg:gap-6">
      <div
        role="group"
        aria-label={t("exerciseViewSwitch")}
        className="sticky sticky-exercise-top z-20 mb-4 grid grid-cols-2 gap-1 rounded-2xl border border-white/40 bg-[rgba(10,14,26,0.92)] p-1 backdrop-blur-xl lg:hidden"
      >
        {referenceFirst ? option("reference", referenceLabel) : option("main", mainLabel)}
        {referenceFirst ? option("main", mainLabel) : option("reference", referenceLabel)}
      </div>
      {referenceFirst ? [referenceSection, mainSection] : [mainSection, referenceSection]}
    </div>
  );
};
