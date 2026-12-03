/**
 * src/hooks/system/useFeatureFlags.ts
 *
 * Feature flags ligados e desligados no Django Admin
 * (`GET /api/feature-flags/`; a lista está em
 * api/selectors/system/feature_flags.py):
 *   - word_of_the_day_manual_refresh: botão de refresh manual da Word of the Day;
 *   - exam_guard_disabled, progress_check_guard_disabled e
 *     placement_guard_disabled: desligam as protecções de integridade da
 *     avaliação respectiva, uma de cada vez (useAssessmentGuard.ts);
 *   - mobile_exam_unlocked, mobile_progress_check_unlocked e
 *     mobile_placement_unlocked: deixam começar o exame, o Progress Check ou o
 *     teste de nivelamento num browser móvel sem a app instalada;
 *   - exam_cooldown_bypassed e progress_check_cooldown_bypassed: ignoram o
 *     período de espera entre tentativas;
 *   - progress_check_unlocked e level_exam_unlocked: deixam abrir o Progress
 *     Check e o Exame de Nível com unidades por fazer, para demonstrações (com
 *     a primeira ligada, passar no Progress Check não avança o percurso).
 * Os que afrouxam a integridade só têm efeito com EXAM_GUARD_TOGGLE_ALLOWED
 * no servidor.
 *
 * Enquanto o pedido está em curso, ou se falhar, todos os flags contam como
 * false: um erro de rede nunca desliga uma protecção.
 *
 * Um único pedido partilhado por todos os consumidores, com cache de 60 s. O
 * pedido é feito quando um componente que use este hook monta, e não em
 * intervalos: a cache diz quando a montagem seguinte volta a perguntar, não
 * que haja sondagem. Uma mudança feita no Django Admin chega ao frontend na
 * primeira montagem passados os 60 s — numa página aberta e parada, só ao
 * recarregá-la.
 */
import { useEffect, useState } from "react";
import { useAuthFetch } from "../auth/useAuthFetch";

/** Os interruptores que o servidor devolve, todos ligados ou desligados. */
export interface FeatureFlags {
  /** Mostra o botão de gerar outra vez a palavra do dia. */
  word_of_the_day_manual_refresh: boolean;
  /** Desliga as protecções de integridade das avaliações. */
  exam_guard_disabled: boolean;
  /** Desliga as protecções de integridade do Progress Check. */
  progress_check_guard_disabled: boolean;
  /** Desliga as protecções de integridade do teste de nivelamento. */
  placement_guard_disabled: boolean;
  /** Deixa começar o exame num browser de telemóvel sem a app instalada. */
  mobile_exam_unlocked: boolean;
  /** Deixa começar o Progress Check num browser de telemóvel sem a app instalada. */
  mobile_progress_check_unlocked: boolean;
  /** Deixa fazer o teste de nivelamento num browser móvel sem a app instalada. */
  mobile_placement_unlocked: boolean;
  /** Ignora o período de espera entre tentativas do exame. */
  exam_cooldown_bypassed: boolean;
  /** Ignora o período de espera entre tentativas do Progress Check. */
  progress_check_cooldown_bypassed: boolean;
  /** Deixa abrir o Progress Check com unidades por fazer. */
  progress_check_unlocked: boolean;
  /** Deixa abrir o exame de nível com unidades por fazer. */
  level_exam_unlocked: boolean;
}

/** Tudo desligado: o valor enquanto o pedido corre e o valor quando ele falha. */
const SAFE_DEFAULTS: FeatureFlags = {
  word_of_the_day_manual_refresh: false,
  exam_guard_disabled: false,
  progress_check_guard_disabled: false,
  placement_guard_disabled: false,
  mobile_exam_unlocked: false,
  mobile_progress_check_unlocked: false,
  mobile_placement_unlocked: false,
  exam_cooldown_bypassed: false,
  progress_check_cooldown_bypassed: false,
  progress_check_unlocked: false,
  level_exam_unlocked: false,
};

/** Durante quanto tempo a resposta anterior serve sem pedir outra vez. */
const CACHE_TTL_MS = 60_000;

/** A última resposta e o instante em que chegou; null antes do primeiro pedido. */
let _cache: { flags: FeatureFlags; fetchedAt: number } | null = null;
/** O pedido em curso, para vários consumidores partilharem o mesmo; null quando não há. */
let _inFlight: Promise<FeatureFlags> | null = null;

/**
 * Devolve a cache se ela ainda for válida, senão junta-se ao pedido em curso
 * ou faz um novo. Uma resposta de erro ou uma excepção dão `SAFE_DEFAULTS` e
 * não ficam em cache.
 */
async function fetchFlags(
  authFetch: ReturnType<typeof useAuthFetch>,
): Promise<FeatureFlags> {
  const now = Date.now();
  if (_cache && now - _cache.fetchedAt < CACHE_TTL_MS) {
    return _cache.flags;
  }
  if (_inFlight) return _inFlight;

  _inFlight = (async () => {
    try {
      const res = await authFetch("/api/feature-flags/");
      if (!res.ok) return SAFE_DEFAULTS;
      const data = await res.json();
      const flags: FeatureFlags = {
        word_of_the_day_manual_refresh: !!data.word_of_the_day_manual_refresh,
        exam_guard_disabled: !!data.exam_guard_disabled,
        progress_check_guard_disabled: !!data.progress_check_guard_disabled,
        placement_guard_disabled: !!data.placement_guard_disabled,
        mobile_exam_unlocked: !!data.mobile_exam_unlocked,
        mobile_progress_check_unlocked: !!data.mobile_progress_check_unlocked,
        mobile_placement_unlocked: !!data.mobile_placement_unlocked,
        exam_cooldown_bypassed: !!data.exam_cooldown_bypassed,
        progress_check_cooldown_bypassed: !!data.progress_check_cooldown_bypassed,
        progress_check_unlocked: !!data.progress_check_unlocked,
        level_exam_unlocked: !!data.level_exam_unlocked,
      };
      _cache = { flags, fetchedAt: Date.now() };
      return flags;
    } catch {
      return SAFE_DEFAULTS;
    } finally {
      _inFlight = null;
    }
  })();

  return _inFlight;
}

/**
 * Devolve os feature flags actuais. `loading` é true só no primeiríssimo
 * pedido (antes de haver cache nenhuma) — os valores começam sempre em
 * SAFE_DEFAULTS (tudo false) até o pedido responder.
 */
export function useFeatureFlags(): FeatureFlags & { loading: boolean } {
  const authFetch = useAuthFetch();

  const [flags, setFlags] = useState<FeatureFlags>(
    _cache?.flags ?? SAFE_DEFAULTS,
  );
  const [loading, setLoading] = useState(!_cache);

  useEffect(() => {
    let cancelled = false;
    fetchFlags(authFetch).then((result) => {
      if (!cancelled) {
        setFlags(result);
        setLoading(false);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [authFetch]);

  return { ...flags, loading };
}
