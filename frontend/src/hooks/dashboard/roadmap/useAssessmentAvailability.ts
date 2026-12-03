/**
 * src/hooks/dashboard/roadmap/useAssessmentAvailability.ts
 *
 * Disponibilidade de uma avaliação (exame de nível ou Progress Check) no
 * roadmap: pede o endpoint de disponibilidade e, durante o período de
 * espera, mantém uma contagem decrescente actualizada a cada segundo.
 */
import { useEffect, useState } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { formatCountdown } from "../../../lib/countdown";

/** O que o hook devolve ao cartão do roadmap. */
interface AssessmentAvailability {
  /** null até à resposta; false durante o período de espera. */
  available: boolean | null;
  /** Tempo até à próxima tentativa (ver `formatCountdown`); "" sem contagem. */
  countdown: string;
}

/**
 * @param availabilityPath caminho do endpoint de disponibilidade; null não
 *   faz o pedido (por exemplo, com a avaliação bloqueada).
 */
export function useAssessmentAvailability(
  availabilityPath: string | null,
): AssessmentAvailability {
  const authFetch = useAuthFetch();

  const [available, setAvailable] = useState<boolean | null>(null);
  const [nextAvailable, setNextAvailable] = useState<Date | null>(null);
  const [countdown, setCountdown] = useState("");

  // Se o pedido falhar, a avaliação conta como disponível.
  useEffect(() => {
    if (!availabilityPath) return;
    authFetch(availabilityPath)
      .then((r) => r.json())
      .then((data) => {
        setAvailable(data.available);
        if (!data.available && data.next_available) {
          setNextAvailable(new Date(data.next_available));
        }
      })
      .catch(() => setAvailable(true));
  }, [availabilityPath, authFetch]);

  // Quando a contagem chega a zero, a avaliação passa a disponível.
  useEffect(() => {
    if (!nextAvailable) return;
    const update = () => {
      const diff = nextAvailable.getTime() - Date.now();
      if (diff <= 0) {
        setAvailable(true);
        setCountdown("");
        return;
      }
      setCountdown(formatCountdown(diff));
    };
    update();
    const interval = setInterval(update, 1000);
    return () => clearInterval(interval);
  }, [nextAvailable]);

  return { available, countdown };
}
