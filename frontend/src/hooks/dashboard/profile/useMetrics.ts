/**
 * src/hooks/dashboard/profile/useMetrics.ts
 *
 * KPIs sem gamificação: tempo total de estudo, taxa de acerto média,
 * tempo até subir de nível, e marcos (factuais — texto + data, nunca
 * pontos/recompensas/desbloqueios). day_streak/longest_streak vêm de
 * useProfile (parte de /api/auth/me/) — não repetidos aqui.
 *
 * KPIs do perfil, sensíveis à variante: recebe a variante activa como
 * argumento (ver Profile.tsx) e volta a pedir /api/profile/metrics/ sempre que
 * ela muda.
 */
import { useState, useEffect } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";

/** Uma subida de nível, na lista do tempo até subir. */
export interface TimeToLevelUpEntry {
  /** Nível atingido (ex.: "B1"). */
  level: string;
  /** Data (ISO) em que o nível ficou concluído. */
  completed_at: string;
  /** Dias desde a subida anterior; null na primeira, que não tem anterior. */
  days_since_previous: number | null;
}

/** Um marco factual do percurso: o que aconteceu e quando. */
export interface Milestone {
  // "first_lesson_completed": primeiro step/lição individual concluído, com
  // timestamp real (completed_steps_log em progress.py).
  // "first_unit_completed": primeira unidade inteira terminada.
  type: "first_lesson_completed" | "first_unit_completed" | "first_exam_passed" | "level_reached";
  /** Nível a que o marco diz respeito; ausente nos marcos que não têm nível. */
  level?: string;
  /** Data (ISO) em que o marco aconteceu. */
  date: string;
}

/** Os quatro KPIs do perfil e o estado do pedido que os traz. */
export interface UseMetricsReturn {
  /** Tempo total de estudo da variante, em segundos. */
  totalStudySeconds: number;
  /** Taxa de acerto média, em percentagem; null sem respostas suficientes. */
  averageAccuracy: number | null;
  /** As subidas de nível, com os dias que cada uma demorou. */
  timeToLevelUp: TimeToLevelUpEntry[];
  /** Os marcos do percurso, pela ordem em que o servidor os dá. */
  milestones: Milestone[];
  /** true enquanto o pedido das métricas está a decorrer. */
  metricsLoading: boolean;
}

/**
 * Busca os KPIs do perfil e volta a buscá-los quando a variante muda.
 *
 * @param variant Variante de que se pedem as métricas.
 */
export function useMetrics(variant: "UK" | "US" = "UK"): UseMetricsReturn {
  const authFetch = useAuthFetch();

  const [totalStudySeconds, setTotalStudySeconds] = useState(0);
  const [averageAccuracy, setAverageAccuracy] = useState<number | null>(null);
  const [timeToLevelUp, setTimeToLevelUp] = useState<TimeToLevelUpEntry[]>([]);
  const [milestones, setMilestones] = useState<Milestone[]>([]);
  const [metricsLoading, setMetricsLoading] = useState(true);

  // Função definida dentro do effect (evita setState no corpo literal do
  // effect).
  useEffect(() => {
    const fetchMetrics = async () => {
      setMetricsLoading(true);
      try {
        const res = await authFetch(`/api/profile/metrics/?variant=${variant}`);
        const data = res.ok ? await res.json() : null;
        setTotalStudySeconds(data?.total_study_seconds ?? 0);
        setAverageAccuracy(data?.average_accuracy ?? null);
        setTimeToLevelUp(Array.isArray(data?.time_to_level_up) ? data.time_to_level_up : []);
        setMilestones(Array.isArray(data?.milestones) ? data.milestones : []);
      } catch {
        setTotalStudySeconds(0);
        setAverageAccuracy(null);
        setTimeToLevelUp([]);
        setMilestones([]);
      } finally {
        setMetricsLoading(false);
      }
    };
    fetchMetrics();
  }, [variant, authFetch]);

  return {
    totalStudySeconds,
    averageAccuracy,
    timeToLevelUp,
    milestones,
    metricsLoading,
  };
}

/** Formata segundos como "Xh Ym" (ou só "Ym" se for menos de 1 hora) —
 * mesmo estilo do formatExamDuration em lib/examDurations.ts. */
export function formatStudyTime(totalSeconds: number): string {
  const totalMinutes = Math.floor(totalSeconds / 60);
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  if (hours === 0) return `${minutes}m`;
  if (minutes === 0) return `${hours}h`;
  return `${hours}h ${minutes}m`;
}
