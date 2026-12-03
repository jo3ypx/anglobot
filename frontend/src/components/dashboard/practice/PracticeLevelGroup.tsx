/**
 * src/components/dashboard/practice/PracticeLevelGroup.tsx
 *
 * As peças com que as listas do Practice se organizam: o nome de uma unidade e
 * o grupo de um nível, que abre e fecha.
 *
 * Com os seis níveis desbloqueados, uma lista corrida põe no ecrã tudo o que
 * existe no banco de uma vez. O nível passa a ser uma gaveta: fechada, mostra
 * quantos exercícios tem e quantos estão feitos; aberta, mostra as unidades,
 * cada uma com o seu nome e a sua lista.
 *
 * O nome da unidade é o do roadmap — "Unidade 2 — Going to extremes" —, porque
 * é por ele que o aluno a conhece. O título sozinho não diz em que ponto do
 * percurso ela fica.
 */
import React from "react";
import { ChevronDown } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";

/* ─── NOME DA UNIDADE ──────────────────────────────────────────────────────── */

/** Props do `PracticeUnitHeading`. */
interface PracticeUnitHeadingProps {
  /** Número da unidade dentro do nível; 0 ou menos esconde o "Unidade N —". */
  order: number;
  /** Título da unidade, em inglês como no roadmap. */
  title: string;
  /** id para o `aria-labelledby` da secção da unidade. */
  headingId?: string;
}

/**
 * O nome da unidade com a linha que o separa do que vem a seguir.
 *
 * O nome é um texto só, montado como no perfil
 * (dashboard/profile/CompletedLessonsSection.tsx). Partido em dois elementos
 * — o "Unidade N —" de um lado, o título do outro — o nome acessível do
 * cabeçalho perde o espaço entre eles, porque o cálculo do nome corta os
 * espaços nas pontas de cada elemento antes de os juntar: dava "Unidade 1
 * —Hello!" a quem usa leitor de ecrã.
 */
export const PracticeUnitHeading: React.FC<PracticeUnitHeadingProps> = ({
  order,
  title,
  headingId,
}) => {
  const { t } = useTranslation();
  return (
    <div className="flex items-center gap-3">
      <h3 id={headingId} className="text-base font-bold text-white">
        {order > 0 ? `${t("unitLabel")} ${order} — ${title}` : title}
      </h3>
      <span aria-hidden="true" className="h-px flex-1 bg-white/15" />
    </div>
  );
};

/* ─── GAVETA DE UM NÍVEL ───────────────────────────────────────────────────── */

/** Props do `PracticeLevelGroup`. */
interface PracticeLevelGroupProps {
  /** Nível CEFR ("A1", "B2", …), que dá o nome à gaveta. */
  level: string;
  /** Linha pequena ao lado do nível (quantos estão feitos, quantas secções). */
  summary: string;
  /** A gaveta está aberta. */
  open: boolean;
  /** Abre ou fecha a gaveta. */
  onToggle: () => void;
  /** Prefixo dos ids do cabeçalho e do painel, único na página. */
  idPrefix: string;
  /** As unidades do nível. */
  children: React.ReactNode;
}

/**
 * Desenha a gaveta de um nível: o cabeçalho que abre e fecha, e o painel com
 * as unidades. Fechada, o conteúdo sai do DOM — com os seis níveis à vista,
 * manter as listas todas montadas não traz nada.
 */
export const PracticeLevelGroup: React.FC<PracticeLevelGroupProps> = ({
  level,
  summary,
  open,
  onToggle,
  idPrefix,
  children,
}) => (
  <section
    aria-labelledby={`${idPrefix}-heading`}
    className="overflow-hidden rounded-2xl border border-white/15 bg-[rgba(10,14,26,0.55)]"
  >
    <h2 id={`${idPrefix}-heading`}>
      {/* O `aria-label` monta o nome do botão: o cálculo do nome acessível
          junta os textos dos filhos sem espaço entre eles, e o nível colava-se
          ao resumo ("A13 de 7 feitos"). */}
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={open}
        aria-controls={`${idPrefix}-panel`}
        aria-label={`${level} — ${summary}`}
        className="flex min-h-16 w-full items-center gap-4 px-5 py-4 text-left transition-colors hover:bg-white/5"
      >
        <span className="rounded-lg border border-indigo-300/30 bg-indigo-500/15 px-3 py-1 text-sm font-black text-indigo-100">
          {level}
        </span>
        <span className="flex-1 text-sm font-bold text-white/80">{summary}</span>
        <ChevronDown
          size={20}
          aria-hidden="true"
          className={`shrink-0 text-white/80 transition-transform ${open ? "rotate-180" : ""}`}
        />
      </button>
    </h2>
    {open && (
      <div id={`${idPrefix}-panel`} className="space-y-6 border-t border-white/10 p-5">
        {children}
      </div>
    )}
  </section>
);
