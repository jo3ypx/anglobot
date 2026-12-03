/**
 * src/hooks/dashboard/roadmap/useRoadmap.ts
 *
 * Roadmap de lições do utilizador (/api/roadmap/) e variante activa.
 * Recarrega quando o nível muda, quando uma unidade é concluída e quando a
 * variante muda na barra lateral.
 */

import { useState, useEffect, useCallback } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import {
  useLevelUpdated,
  useUnitCompleted,
  useVariantChanged,
} from "../shared/useProfileSync";
import { translate } from "../../../i18n/translate";

/* ─── TYPES ────────────────────────────────────────────────────────────────── */

/** A variante do inglês de uma conta. */
export type EnglishVariant = "UK" | "US";

/** Uma unidade do currículo, como vem em `/api/roadmap/`. */
export interface RoadmapUnit {
  /** Código da unidade, que serve de chave nas rotas e no progresso. */
  id: string;
  /** Posição da unidade dentro do nível. */
  order: number;
  /** Nome da unidade, mostrado no cartão. */
  title: string;
  /** Tema da unidade, mostrado por baixo do nome. */
  topic: string;
  /** Concluída, a que está a decorrer, ou ainda trancada. */
  lock_status: "completed" | "current" | "locked";
  /**
   * A unidade ainda não está construída: falta-lhe algum step ou o Progress
   * Check nesta variante (selectors/curriculum/curriculum.py:
   * unit_under_construction). O roadmap tapa com blur o que vem depois dos
   * steps que ela tem, até ao fim do nível.
   */
  under_construction: boolean;
  /**
   * Unidade **só Introduction** por desenho: não está em
   * construção e não tem Progress Check, por isso o roadmap não desenha
   * esse cartão. Conclui-se quando a Introduction se conclui.
   */
  intro_only?: boolean;
  /** Ids dos steps que a unidade tem, pela ordem em que decorrem. */
  steps: string[];
  /** O que a conversa da unidade trata. */
  conversation: {
    /** Formato da conversa. */
    mode?: string;
    /** Situação em que a conversa decorre. */
    scenario?: string;
    /** Texto que situa a conversa. */
    context?: string;
    /** O que o aluno tem de conseguir fazer no fim. */
    objectives?: string[];
  };
  /** Tipos de exercício que a unidade usa. */
  exercise_types: string[];
  /** Tipos de avaliação que a unidade usa. */
  assessment_types: string[];
  /** As regras do Progress Check da unidade; ausente quando ela não o tem. */
  progress_check?: {
    /** O Progress Check está ligado nesta unidade. */
    enabled?: boolean;
    /** Pontuação mínima para passar, em percentagem. */
    minimum_score_to_pass?: number;
    /** Peso de cada componente na pontuação final. */
    components?: Record<string, number>;
  };
  /** Palavras que mudam entre as duas variantes, por chave da palavra. */
  variant_vocabulary: Record<string, { british: string; american: string }>;
}

/** Um nível do currículo, com as suas unidades. */
export interface RoadmapLevel {
  /** Código do nível, que serve de chave. */
  id: string;
  /** Nível CEFR (A1 a C2). */
  cefr: string;
  /** Nome do nível, mostrado no cabeçalho do bloco. */
  label: string;
  /** Descrição do nível, mostrada por baixo do nome. */
  description: string;
  /** As unidades do nível, pela ordem em que decorrem. */
  units: RoadmapUnit[];
  /** O nível tem exame nesta variante (exercícios nos quatro módulos). */
  has_exam: boolean;
  /**
   * O exame deste nível foi aprovado.
   *
   * É o que certifica o nível: o visto do separador e o cartão do exame
   * concluído saem daqui, e não de as unidades estarem todas feitas.
   */
  exam_passed: boolean;
}

/** A resposta de `/api/roadmap/`: o percurso e o ponto onde o aluno vai. */
export interface RoadmapResponse {
  /** A variante a que este roadmap pertence. */
  variant: string;
  /** Nível em que o aluno está, e o último que o roadmap mostra. */
  current_roadmap_level: string;
  /** Unidade em que o aluno está; null quando o currículo não tem nenhuma. */
  current_unit_id: string | null;
  /** Step em que o aluno está; "lesson_intro" numa conta sem progresso. */
  current_step_id: string;
  /** Steps já concluídos, cada um na forma "unidade:step". */
  completed_steps: string[];
  // Recursos já vistos, "unit_code:resource_key"
  // (services/user/user_progress.py: resource_mark_seen).
  viewed_step_resources: string[];
  /** Os níveis a mostrar, do nível do teste de nivelamento até ao actual. */
  levels: RoadmapLevel[];
}

/** Estado e acções do roadmap. */
export interface UseRoadmapReturn {
  /** O roadmap carregado; null antes da primeira resposta e depois de uma falha. */
  roadmap: RoadmapResponse | null;
  /** true enquanto um pedido está em curso. */
  loading: boolean;
  /** Mensagem do último pedido falhado, já traduzida; null quando não há. */
  error: string | null;
  /** A variante do roadmap no ecrã; "UK" até o perfil responder. */
  activeVariant: EnglishVariant;
  /** Nível em que o aluno está; "A1" até a primeira resposta chegar. */
  currentRoadmapLevel: string;
  /**
   * Pede o roadmap e substitui o que está no ecrã. Sem variante, vem a activa
   * da conta.
   */
  fetchRoadmap: (variant?: EnglishVariant) => Promise<void>;
}

/* ─── HOOK ─────────────────────────────────────────────────────────────────── */

/**
 * Lê a variante activa da conta e o roadmap dessa variante, e volta a ler
 * quando o nível muda, quando uma unidade é concluída e quando a barra lateral
 * troca de variante.
 */
export function useRoadmap(): UseRoadmapReturn {
  const authFetch = useAuthFetch();

  const [roadmap, setRoadmap] = useState<RoadmapResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeVariant, setActiveVariant] = useState<EnglishVariant>("UK");
  const [currentRoadmapLevel, setCurrentRoadmapLevel] = useState("A1");

  /**
   * Pede o roadmap. Sem variante, o servidor usa a activa da conta e diz na
   * resposta qual foi — é o que permite pedir já, sem esperar pelo perfil.
   */
  const fetchRoadmap = useCallback(async (variant?: EnglishVariant) => {
    setLoading(true);
    setError(null);
    try {
      const query = variant ? `?${new URLSearchParams({ variant })}` : "";
      const res = await authFetch(`/api/roadmap/${query}`);
      if (!res.ok) throw new Error(`Failed to load roadmap (${res.status})`);
      const data = (await res.json()) as RoadmapResponse;
      setRoadmap(data);
      // A variante do ecrã vem da própria resposta: assim o pedido não precisa
      // de a saber de antemão, e o que está desenhado nunca é de uma variante
      // diferente da que o cabeçalho anuncia.
      if (data.variant === "UK" || data.variant === "US") setActiveVariant(data.variant);
      if (data.current_roadmap_level) setCurrentRoadmapLevel(data.current_roadmap_level);
    } catch {
      setError(translate("roadmapLoadFailed"));
    } finally {
      setLoading(false);
    }
  }, [authFetch]);

  // O roadmap parte à primeira montagem, sem variante: o servidor usa a activa
  // da conta e devolve-a na resposta.
  //
  // Esperar pelo perfil só para saber a variante punha duas idas e voltas em
  // série antes de haver alguma coisa para desenhar — com o refresh do token à
  // frente delas, três. O perfil é pedido pela barra lateral na mesma
  // montagem, em paralelo com isto.
  //
  // O pedido fica dentro de uma função assíncrona própria: os setState de
  // `fetchRoadmap` correm a partir dela e não no corpo do efeito, que é o que
  // a regra `react-hooks/set-state-in-effect` exige.
  useEffect(() => {
    const load = async () => {
      await fetchRoadmap();
    };
    void load();
  }, [fetchRoadmap]);

  // Quando o nível muda (exame completado), recarregar o roadmap
  useLevelUpdated(
    useCallback(() => {
      fetchRoadmap(activeVariant ?? "UK");
    }, [fetchRoadmap, activeVariant]),
  );

  // Quando uma unidade é concluída, recarregar o roadmap
  useUnitCompleted(
    useCallback(() => {
      fetchRoadmap(activeVariant ?? "UK");
    }, [fetchRoadmap, activeVariant]),
  );

  // A troca de variante na barra lateral muda a variante activa e recarrega o
  // roadmap da variante nova.
  useVariantChanged(
    useCallback(
      ({ variant }) => {
        setActiveVariant(variant);
        fetchRoadmap(variant);
      },
      [fetchRoadmap],
    ),
  );

  return {
    roadmap,
    loading,
    error,
    activeVariant,
    currentRoadmapLevel,
    fetchRoadmap,
  };
}
