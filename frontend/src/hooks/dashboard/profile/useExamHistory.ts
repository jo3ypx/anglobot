/**
 * src/hooks/dashboard/profile/useExamHistory.ts
 *
 * Busca em paralelo o histórico de exames de nível e de Progress Checks
 * concluídos (api/selectors/exam/exam.py:exam_history_get e
 * progress_check_history_get) e expõe-o para a página de Perfil.
 *
 * Um pedido que falhe ou devolva algo que não seja uma lista deixa o histórico
 * correspondente vazio; não há erro mostrado ao aluno.
 */
import { useState, useEffect } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";

/** Texto qualitativo de um módulo, em dois blocos; ambos vazios quando não foi gerado. */
export interface PatternFeedback {
  /** O que o aluno fez bem. */
  strengths: string;
  /** O que o aluno pode trabalhar. */
  areas_to_improve: string;
}

/** Nota e justificação de um critério do Cambridge. */
export interface CriterionScore {
  /** Banda de 0 a 5. */
  score: number;
  /** A frase que a justifica. */
  justification: string;
}

/** Avaliação de um exercício de Writing ou de Speaking, critério a critério. */
export interface CriteriaFeedbackEntry {
  /** Tipo do exercício avaliado. */
  exercise_type?: string;
  /** Por nome de critério, a nota e a justificação. */
  criteria?: Record<string, CriterionScore>;
  /** Nota do exercício. */
  score?: number;
}

/**
 * O que um módulo de Writing ou de Speaking traz gravado, por chave de topo.
 *
 * São três formas, e o painel tem de ler as três porque as sessões já gravadas
 * não se reescrevem:
 *
 *   1. por número de exercício, cada entrada com `criteria` — a forma que o
 *      Writing escreve dos dois lados, e a que o Speaking passou a escrever;
 *   2. por nome de critério, sem chave de exercício — o Speaking do exame nas
 *      sessões antigas;
 *   3. por tipo de exercício, com os critérios no topo da entrada e sem
 *      `criteria` — o Speaking do Progress Check nas sessões antigas.
 *
 * O Progress Check acrescenta ainda uma chave `objective`, que é o
 * certo-ou-errado por pergunta e não um exercício avaliado.
 *
 * listening/reading/use_of_english usam PatternFeedback (texto por padrão,
 * nunca por pergunta concreta — ver pattern_feedback.py).
 */
export type CriteriaFeedback = Record<string, unknown>;
export interface ExamFeedback {
  /** Texto do módulo de Listening. */
  listening: PatternFeedback;
  /** Texto do módulo de Reading. */
  reading: PatternFeedback;
  /** Texto do módulo de Use of English. */
  use_of_english: PatternFeedback;
  /** Feedback por critério do módulo de Writing. */
  writing: CriteriaFeedback;
  /** Feedback por critério do módulo de Speaking. */
  speaking: CriteriaFeedback;
}

/**
 * O mesmo para um Progress Check, onde Reading e Use of English são um só
 * módulo.
 */
export interface ProgressCheckFeedback {
  /** Texto do módulo de Listening. */
  listening: PatternFeedback;
  /** Texto do módulo de Reading and Use of English. */
  reading_use_of_english: PatternFeedback;
  /** Feedback por critério do módulo de Writing. */
  writing: CriteriaFeedback;
  /** Feedback por critério do módulo de Speaking. */
  speaking: CriteriaFeedback;
}

/** Um exame de nível concluído, tal como o Perfil o mostra. */
export interface ExamHistoryEntry {
  /** Sessão de exame a que a entrada pertence. */
  session_id: number;
  /** Nível tentado; é nele que a pontuação na escala é ancorada. */
  level: string;
  /** Variante do inglês em que o exame foi feito ("UK" ou "US"). */
  variant: string;
  /** Nível certificado pelo resultado; null quando o exame não certificou nenhum. */
  certified_level: string | null;
  /** O exame foi aprovado. */
  passed: boolean;
  /** Percentagem global do exame. */
  percentage: number;
  /** A percentagem convertida para a escala do Cambridge, ancorada no nível tentado. */
  cambridge_scale_score: number;
  /** Data de conclusão em ISO; null quando não foi registada. */
  completed_at: string | null;
  /**
   * A tentativa foi aberta com unidades do nível por fazer, pela feature flag
   * "level_exam_unlocked": não certificou nível nenhum nem mexeu no percurso,
   * e o histórico diz que foi uma demonstração em vez de a mostrar como uma
   * tentativa igual às outras.
   */
  demo?: boolean;
  /** Feedback por módulo; não inclui a correcção pergunta a pergunta. */
  feedback: ExamFeedback;
}

/** Um Progress Check concluído, tal como o Perfil o mostra. */
export interface ProgressCheckHistoryEntry {
  /** Sessão de Progress Check a que a entrada pertence. */
  session_id: number;
  /** Código da unidade avaliada. */
  unit_code: string;
  /** Título da unidade avaliada. */
  unit_title: string;
  /** Variante do inglês em que foi feito ("UK" ou "US"). */
  variant: string;
  /** Nota obtida. */
  score: number;
  /** O Progress Check foi aprovado. */
  passed: boolean;
  /** Data de conclusão em ISO; null quando não foi registada. */
  completed_at: string | null;
  /**
   * A tentativa foi aberta fora da ordem do percurso pela feature flag
   * "progress_check_unlocked": não conta para o percurso, e o
   * histórico diz que foi uma demonstração em vez de a mostrar como uma
   * tentativa igual às outras.
   */
  demo?: boolean;
  /** Feedback por módulo; não inclui a correcção pergunta a pergunta. */
  feedback: ProgressCheckFeedback;
}

/** O que o hook devolve à página de Perfil. */
export interface UseExamHistoryReturn {
  /** Exames de nível concluídos, do mais recente para o mais antigo. */
  examHistory: ExamHistoryEntry[];
  /** Progress Checks concluídos, do mais recente para o mais antigo. */
  progressCheckHistory: ProgressCheckHistoryEntry[];
  /** Os dois pedidos ainda estão a decorrer. */
  historyLoading: boolean;
}

/**
 * Pede os dois históricos em paralelo quando o hook monta e sempre que o
 * `authFetch` mudar.
 */
export function useExamHistory(): UseExamHistoryReturn {
  const authFetch = useAuthFetch();

  const [examHistory, setExamHistory] = useState<ExamHistoryEntry[]>([]);
  const [progressCheckHistory, setProgressCheckHistory] = useState<
    ProgressCheckHistoryEntry[]
  >([]);
  const [historyLoading, setHistoryLoading] = useState(true);

  // Função definida dentro do effect (evita setState no corpo literal do
  // effect).
  useEffect(() => {
    const fetchHistory = async () => {
      setHistoryLoading(true);
      try {
        const [examRes, pcRes] = await Promise.all([
          authFetch("/api/exam/history/"),
          authFetch("/api/progress-check/history/"),
        ]);
        const examData = examRes.ok ? await examRes.json() : [];
        const pcData = pcRes.ok ? await pcRes.json() : [];
        setExamHistory(Array.isArray(examData) ? examData : []);
        setProgressCheckHistory(Array.isArray(pcData) ? pcData : []);
      } catch {
        setExamHistory([]);
        setProgressCheckHistory([]);
      } finally {
        setHistoryLoading(false);
      }
    };
    fetchHistory();
  }, [authFetch]);

  return { examHistory, progressCheckHistory, historyLoading };
}
