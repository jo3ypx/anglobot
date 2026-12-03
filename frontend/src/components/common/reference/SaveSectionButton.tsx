/**
 * src/components/common/reference/SaveSectionButton.tsx
 *
 * O botão *Guardar* de uma secção de uma ficha: *Guardar* grava
 * com um clique e passa a *Guardada* (`aria-pressed`); carregar em *Guardada*
 * retira, sem confirmação — a secção continua ali e guarda-se de novo com
 * outro clique.
 *
 * Só aparece dentro de um SavedSectionsContext (hooks/dashboard/practice/
 * savedSectionsContext.ts; a página fornece o estado de useSavedSections) e
 * para uma secção com referência (`sectionRef`): as fichas, nunca os cartões escritos no guião.
 */
import React, { useContext } from "react";
import { Bookmark, BookmarkCheck } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import type { SectionRef } from "../../../hooks/dashboard/practice/useSavedSections";
import { SavedSectionsContext } from "../../../hooks/dashboard/practice/savedSectionsContext";

/**
 * Botão que alterna a secção entre guardada e não guardada. Não desenha nada
 * fora do contexto, antes de a lista dos guardados carregar, ou se esse
 * carregamento falhar — sem a lista não se sabe o estado a mostrar.
 *
 * @param sectionRef Referência da secção na ficha.
 * @param title Título da secção, usado no rótulo lido pelo leitor de ecrã.
 */
export const SaveSectionButton: React.FC<{ sectionRef: SectionRef; title: string }> = ({ sectionRef, title }) => {
  /** Estado dos guardados, fornecido pela página (useSavedSections). */
  const saved = useContext(SavedSectionsContext);
  const { t } = useTranslation();
  if (!saved || !saved.loaded || saved.loadFailed) return null;
  /** A secção já está guardada. */
  const pressed = saved.isSaved(sectionRef);
  return (
    <button
      type="button"
      onClick={() => void saved.toggle(sectionRef)}
      aria-pressed={pressed}
      aria-label={`${t(pressed ? "sectionSaved" : "saveSection")}: ${title}`}
      className={`inline-flex min-h-11 shrink-0 items-center gap-1.5 rounded-xl border px-3 text-xs font-black uppercase tracking-widest transition-colors ${
        pressed
          ? "border-emerald-400/40 bg-emerald-500/15 text-emerald-200 hover:bg-emerald-500/25"
          : "border-white/20 bg-white/5 text-white/90 hover:bg-white/10"
      }`}
    >
      {pressed ? <BookmarkCheck size={14} aria-hidden="true" /> : <Bookmark size={14} aria-hidden="true" />}
      {t(pressed ? "sectionSaved" : "saveSection")}
    </button>
  );
};

/** O erro do último guardar/retirar, anunciado; nada sem erro. */
export const SavedSectionsError: React.FC = () => {
  const saved = useContext(SavedSectionsContext);
  const { t } = useTranslation();
  return (
    <p role="alert" className="text-sm font-bold text-red-300 empty:hidden">
      {saved?.error ? t(saved.error) : ""}
    </p>
  );
};
