/**
 * src/hooks/dashboard/practice/savedSectionsContext.ts
 *
 * O estado das secções guardadas (useSavedSections) partilhado pela página que
 * desenha fichas com o botão *Guardar* (components/common/reference/
 * SaveSectionButton.tsx). Sem provider, o botão não aparece.
 */
import { createContext } from "react";
import type { UseSavedSectionsReturn } from "./useSavedSections";

/**
 * O contexto lido pelo SaveSectionButton. Começa em `null`, e é esse valor que
 * o botão usa para se esconder quando está a ser desenhado fora de uma página
 * com provider.
 */
export const SavedSectionsContext = createContext<UseSavedSectionsReturn | null>(null);
