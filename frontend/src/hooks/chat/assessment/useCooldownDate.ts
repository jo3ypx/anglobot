/**
 * src/hooks/chat/assessment/useCooldownDate.ts
 *
 * Data a partir da qual a avaliação pode ser repetida, para os avisos de
 * saída e de cancelamento do exame de nível e do Progress Check.
 *
 * Vem do endpoint de disponibilidade — a mesma fonte do cartão do roadmap
 * (hooks/dashboard/roadmap/useAssessmentAvailability.ts) e do modal de
 * resultado —, e não de uma conta feita aqui: o período de espera conta-se do
 * início da sessão e não da saída, e o número de dias é do servidor
 * (backend: selectors/exam/exam.py e selectors/progress_check/progress_check.py).
 *
 * Com uma sessão em curso, essa sessão já conta para o período de espera, por
 * isso a resposta traz a data que vale se a tentativa terminar aqui.
 */
import { useEffect, useState } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";

/**
 * Lê a data da próxima tentativa.
 *
 * @param path Caminho do endpoint de disponibilidade; null não faz pedido —
 *   é o que se passa fora de uma avaliação e antes de haver sessão.
 * @returns A data, ou null enquanto não houver resposta, sem período de
 *   espera em curso, ou se o pedido falhar. Quem a usa tem de ter texto para
 *   o caso de ela faltar.
 */
export function useCooldownDate(path: string | null): Date | null {
  const authFetch = useAuthFetch();
  const [nextAvailable, setNextAvailable] = useState<Date | null>(null);

  useEffect(() => {
    if (!path) return;
    let cancelled = false;
    authFetch(path)
      .then((res) => res.json())
      .then((data: { next_available?: string }) => {
        if (cancelled || !data.next_available) return;
        const date = new Date(data.next_available);
        if (!Number.isNaN(date.getTime())) setNextAvailable(date);
      })
      .catch(() => {
        // Sem resposta não há data; o aviso usa o texto que nomeia os dias.
      });
    return () => {
      cancelled = true;
    };
  }, [path, authFetch]);

  // Sem caminho não há data a mostrar, mesmo que uma resposta anterior tenha
  // deixado uma: o estado fica onde está e a leitura é que decide.
  return path ? nextAvailable : null;
}
