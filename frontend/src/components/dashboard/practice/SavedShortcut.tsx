/**
 * src/components/dashboard/practice/SavedShortcut.tsx
 *
 * O atalho para o cartão *Guardados*, no cabeçalho de uma página do Practice,
 * ao lado das outras acções da página.
 *
 * Aparece em qualquer página que tenha material seu guardado — as palavras na
 * palavra do dia, as secções de ficha em cada skill — e leva ao filtro dessa
 * página, já escolhido (`?filter=`): quem está na gramática e carrega aqui
 * quer as secções de gramática, não a primeira lista que tenha alguma coisa.
 *
 * Sem nada guardado não se desenha: um atalho para uma lista vazia não é um
 * atalho.
 */
import React from "react";
import { Bookmark } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { savedPath, type SavedFilter } from "../../../lib/savedFilters";

/** Props do `SavedShortcut`. */
interface SavedShortcutProps {
  /** Filtro que a página abre nos Guardados ("words", "grammar", …). */
  filter: SavedFilter;
  /** Quantos itens desse filtro existem; 0 esconde o atalho. */
  count: number;
  /** Sai da página para o caminho dado (usePracticePageExit). */
  onLeave: (path: string) => void;
}

/** O botão do atalho, com a contagem; null quando não há nada guardado. */
export const SavedShortcut: React.FC<SavedShortcutProps> = ({ filter, count, onLeave }) => {
  const { t } = useTranslation();
  if (count <= 0) return null;
  return (
    <button
      type="button"
      onClick={() => onLeave(savedPath(filter))}
      className="flex min-h-11 items-center gap-2 rounded-xl border border-white/40 bg-white/5 px-3 text-xs font-bold uppercase tracking-wider text-white transition-colors hover:bg-white/10"
    >
      <Bookmark size={16} aria-hidden="true" />
      {t("viewSavedCount").replace("{count}", String(count))}
    </button>
  );
};
