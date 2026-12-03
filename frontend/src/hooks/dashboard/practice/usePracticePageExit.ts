/**
 * src/hooks/dashboard/practice/usePracticePageExit.ts
 *
 * Saída de uma página do Practice: mostra o modal de saída
 * (components/dashboard/practice/PracticePageModals.tsx) e só depois muda de
 * página, para a navegação ser igual em todos os cartões.
 *
 * Uso:
 *   const { leaving, leave } = usePracticePageExit();
 *   <PracticePageModals card={t("myGrammar")} entering={loading} leaving={leaving} />
 *   <button onClick={() => leave("/dashboard/practice")}>…</button>
 */
import { useCallback, useState } from "react";
import { useNavigate } from "react-router-dom";

/** Tempo com o modal de saída à vista antes de mudar de página. */
export const PRACTICE_LEAVE_MS = 400;

/**
 * Devolve `leaving` (o modal de saída está à vista) e `leave(path)`, que o
 * levanta e navega para `path` passados PRACTICE_LEAVE_MS. Não há forma de
 * cancelar: uma vez chamado o `leave`, a navegação acontece.
 */
export function usePracticePageExit(): {
  leaving: boolean;
  leave: (path: string) => void;
} {
  const navigate = useNavigate();
  const [leaving, setLeaving] = useState(false);

  const leave = useCallback(
    (path: string) => {
      setLeaving(true);
      window.setTimeout(() => navigate(path), PRACTICE_LEAVE_MS);
    },
    [navigate],
  );

  return { leaving, leave };
}
