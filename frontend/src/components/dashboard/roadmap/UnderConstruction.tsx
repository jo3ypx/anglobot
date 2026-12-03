/**
 * src/components/dashboard/roadmap/UnderConstruction.tsx
 *
 * O que ainda não existe no roadmap, tapado com blur: os passos de uma unidade
 * que vêm depois dos steps que ela já tem (e tudo o resto até ao fim do nível),
 * um nível sem nenhum step, ou o exame de um nível que não o tem.
 *
 * Por baixo do blur há cartões genéricos, sem texto nem ícones de steps, para
 * nada se ler através dele; o bloco não se clica (`pointer-events: none`) e os
 * cartões ficam fora da árvore de acessibilidade (`aria-hidden`). Só o aviso
 * por cima é lido.
 */
import React from "react";
import { Construction } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";

/** O que está em construção: o resto de uma unidade, um nível inteiro ou o exame. */
export type UnderConstructionKind = "unit" | "level" | "exam";

/** Chave do título de cada tipo de aviso. */
const TITLE_KEYS: Record<UnderConstructionKind, string> = {
  unit: "underConstructionUnitTitle",
  level: "underConstructionLevelTitle",
  exam: "underConstructionExamTitle",
};

/** Chave do texto de cada tipo de aviso. */
const TEXT_KEYS: Record<UnderConstructionKind, string> = {
  unit: "underConstructionUnitText",
  level: "underConstructionLevelText",
  exam: "underConstructionExamText",
};

/** Um cartão genérico, com a forma de um StepCard, sem conteúdo. */
const PlaceholderCard: React.FC<{ tall?: boolean }> = ({ tall }) => (
  <div
    className={`w-full ${tall ? "h-72" : "h-56"} rounded-[2.5rem] border border-white/10 bg-[#2A2D3E]/40 p-10 flex flex-col items-center gap-5`}
  >
    <div className="w-20 h-20 rounded-[1.8rem] bg-white/10" />
    <div className="h-3 w-24 rounded-full bg-white/10" />
    <div className="h-6 w-48 rounded-full bg-white/15" />
    <div className="h-3 w-64 max-w-full rounded-full bg-white/10" />
  </div>
);

/**
 * Desenha os cartões vazios esbatidos e, por cima, o aviso com o título e o
 * texto do `kind`.
 *
 * @param kind O que está em construção.
 * @param id Id do elemento, para outro lhe poder apontar.
 */
export const UnderConstruction: React.FC<{ kind: UnderConstructionKind; id?: string }> = ({ kind, id }) => {
  const { t } = useTranslation();
  const cards = kind === "exam" ? 1 : 3;

  return (
    <section
      id={id}
      aria-labelledby={`under-construction-${kind}`}
      className="relative w-full mt-4"
      data-testid={`under-construction-${kind}`}
    >
      <div aria-hidden="true" className="flex flex-col gap-10 blur-md select-none pointer-events-none opacity-60">
        {Array.from({ length: cards }, (_, index) => (
          <PlaceholderCard key={index} tall={kind === "exam"} />
        ))}
      </div>
      <div className="absolute inset-0 flex items-center justify-center p-6">
        <div className="max-w-sm rounded-3xl border border-amber-300/40 bg-[rgba(10,14,26,0.92)] px-8 py-6 text-center shadow-2xl backdrop-blur-xl">
          <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-400/15 text-amber-200">
            <Construction size={24} aria-hidden="true" />
          </div>
          <h3 id={`under-construction-${kind}`} className="text-base font-black uppercase tracking-wider text-white">
            {t(TITLE_KEYS[kind])}
          </h3>
          <p className="mt-2 text-sm leading-relaxed text-white/80">{t(TEXT_KEYS[kind])}</p>
        </div>
      </div>
    </section>
  );
};
