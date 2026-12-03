/**
 * src/hooks/chat/lesson/useScriptLesson.ts
 *
 * Estado de um step de lição com guião (lib/lessonScript.ts): os eventos da
 * conversa e o momento do step, tal como o servidor os guarda
 * (LessonStepSession). O browser não decide nada: envia a acção do aluno e
 * junta os eventos que voltam.
 *
 * - Ao abrir (e depois de um refresh), "begin": um step por concluir
 *   recomeça do início — nada fica guardado antes de o step ser concluído;
 *   um step concluído devolve a conversa toda, só de leitura (o servidor não
 *   deixa alterar um step concluído).
 * - Um 409 (lesson_script_stale) quer dizer que o browser estava
 *   desactualizado (outro separador, duplo clique): pede "start", que devolve
 *   o estado do servidor sem recomeçar, e desenha-o.
 * - A correcção de um exercício é pedida pelo bloco do exercício através de
 *   `grade`, que devolve o resultado no formato do Practice; a parte oral e o
 *   texto do aluno usam `spokenTurn`/`spokenFinish` e `writingFeedback`, que
 *   devolvem o mesmo que os endpoints do Practice. Quando o momento fica
 *   terminado, o servidor devolve o evento actualizado (pontuação, resumo,
 *   feedback), que substitui o que o browser tinha.
 * - Uma acção que falha (rede, 500) não apaga a conversa: `actionFailed` mostra
 *   um aviso e o aluno tenta outra vez; só o pedido inicial usa `failed`.
 */
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { getActiveLanguage } from "../../../i18n/language";
import type { GradeResult, SpokenSummary, SpokenTurn, WritingFeedback } from "../../../lib/practiceBank";
import { reportChatBlock } from "../../../lib/chatModeration";
import {
  mergeEvents,
  type ScriptAction,
  type ScriptEvent,
  type ScriptResponse,
  type ScriptState,
} from "../../../lib/lessonScript";

/** O step que o hook conduz, e se o conduz de todo. */
interface UseScriptLessonParams {
  /** Com false, o hook não faz pedido nenhum; usado fora das lições com guião. */
  enabled: boolean;
  /** Código da unidade; sem ele não se carrega o step. */
  unitId: string | null;
  /** Step dentro da unidade; sem ele não se carrega o step. */
  stepId: string | null;
  /** A variante de inglês em que o guião é servido. */
  variant: string;
}

/** A conversa do step e as acções que o fazem avançar. */
export interface UseScriptLessonReturn {
  /** Os eventos da conversa, pela ordem em que são desenhados. */
  events: ScriptEvent[];
  /** O momento do step tal como o servidor o guarda; null antes do primeiro pedido. */
  state: ScriptState | null;
  /** Pedido em curso (o indicador de escrita e os botões ficam parados). */
  busy: boolean;
  /** O pedido inicial falhou; `retry` volta a tentar. */
  failed: boolean;
  /** Uma acção a meio do step falhou (a conversa fica); some na acção seguinte. */
  actionFailed: boolean;
  /** Tira o aviso da acção falhada. */
  dismissActionFailed: () => void;
  /** Volta a carregar o step depois de o pedido inicial ter falhado. */
  retry: () => void;
  /** Avança para o momento seguinte a partir de um bloco; false se o pedido não passou. */
  continueBlock: (blockId: string) => Promise<boolean>;
  /** Resposta a um momento aberto ou pergunta livre; false se não foi entregue. */
  sendText: (text: string) => Promise<boolean>;
  /** Manda corrigir as respostas de um bloco de exercícios e devolve o resultado. */
  grade: (blockId: string, answers: Record<string, string>, attempt: "first" | "retry") => Promise<GradeResult>;
  /**
   * Envia uma fala da parte oral e devolve a resposta do bot para essa fase.
   *
   * @param blockId O bloco oral a que a fala pertence.
   * @param phase A fase da conversa dentro do bloco.
   * @param transcript O que o aluno disse, já transcrito.
   * @param history As falas anteriores da mesma conversa.
   */
  spokenTurn: (
    blockId: string,
    phase: number,
    transcript: string,
    history: Array<{ role: "assistant" | "user"; content: string }>,
  ) => Promise<SpokenTurn>;
  /** Fecha a parte oral com todas as transcrições e devolve o resumo. */
  spokenFinish: (blockId: string, transcripts: Record<string, string>) => Promise<SpokenSummary>;
  /** Manda comentar o texto do aluno, na primeira versão ou na reescrita. */
  writingFeedback: (blockId: string, text: string, stage: "first" | "rewrite") => Promise<WritingFeedback>;
}

/** Conduz um step com guião contra POST /api/lesson/script/. */
export function useScriptLesson({
  enabled,
  unitId,
  stepId,
  variant,
}: UseScriptLessonParams): UseScriptLessonReturn {
  const authFetch = useAuthFetch();
  const [events, setEvents] = useState<ScriptEvent[]>([]);
  const [state, setState] = useState<ScriptState | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [actionFailed, setActionFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const stateRef = useRef<ScriptState | null>(null);
  useLayoutEffect(() => {
    stateRef.current = state;
  });

  const post = useCallback(
    async (action: ScriptAction, extra: Record<string, unknown> = {}): Promise<Response> =>
      authFetch("/api/lesson/script/", {
        method: "POST",
        // ui_language: a língua dos comentários do feedback do texto.
        json: { unit_id: unitId, step: stepId, variant, action, ui_language: getActiveLanguage(), ...extra },
      }).then(async (res) => {
        // O bloqueio da conta fecha o step a meio (a terceira ofensa, escrita
        // aqui ou noutra conversa). O aviso é o mesmo de todas as conversas, e
        // quem o mostra é o ChatInterface; o step não precisa de ser limpo,
        // porque um step por concluir recomeça do princípio na próxima
        // abertura (services/lesson/script/service.py: a acção "begin").
        await reportChatBlock(res);
        return res;
      }),
    [authFetch, unitId, stepId, variant],
  );

  /** Carrega o step: "begin" ao abrir a página (recomeça um step por concluir), "start" depois de um 409. */
  const load = useCallback(async (action: "begin" | "start" = "start") => {
    let res = await post(action);
    // Dois "begin" ao mesmo tempo (o StrictMode monta duas vezes em
    // desenvolvimento): o segundo encontra o step já recomeçado pelo primeiro.
    if (action === "begin" && res.status === 409) res = await post("start");
    if (!res.ok) throw new Error(String(res.status));
    const data = (await res.json()) as ScriptResponse;
    setEvents(data.events);
    setState(data.state);
  }, [post]);

  // Ao abrir (e ao mudar de step, variante ou tentativa), carrega o step.
  useEffect(() => {
    if (!enabled || !unitId || !stepId) return;
    let cancelled = false;
    const run = async () => {
      setBusy(true);
      setFailed(false);
      try {
        await load("begin");
      } catch {
        if (!cancelled) setFailed(true);
      } finally {
        if (!cancelled) setBusy(false);
      }
    };
    void run();
    return () => {
      cancelled = true;
    };
  }, [enabled, unitId, stepId, load, attempt]);

  /** Envia uma acção que devolve eventos novos; num 409 recarrega o estado do servidor. */
  const act = useCallback(
    async (action: ScriptAction, extra: Record<string, unknown>): Promise<boolean> => {
      setBusy(true);
      setActionFailed(false);
      try {
        const res = await post(action, extra);
        if (res.status === 409) {
          await load();
          return false;
        }
        if (!res.ok) throw new Error(String(res.status));
        const data = (await res.json()) as ScriptResponse;
        setEvents((prev) => mergeEvents(prev, data.events));
        setState(data.state);
        return true;
      } catch {
        setActionFailed(true);
        return false;
      } finally {
        setBusy(false);
      }
    },
    [post, load],
  );

  /**
   * Acção pedida por um bloco (correcção, parte oral, texto) que devolve um
   * resultado ao bloco. Num 409 recarrega o estado do servidor e falha (o
   * bloco mostra o seu aviso de erro); os eventos actualizados entram na conversa.
   */
  const blockAction = useCallback(
    async <T,>(action: ScriptAction, extra: Record<string, unknown>): Promise<T> => {
      const res = await post(action, extra);
      if (res.status === 409) {
        await load();
        throw new Error("409");
      }
      if (!res.ok) throw new Error(String(res.status));
      const data = (await res.json()) as ScriptResponse & { result: T };
      setState(data.state);
      if (data.events.length) setEvents((prev) => mergeEvents(prev, data.events));
      return data.result;
    },
    [post, load],
  );

  const continueBlock = useCallback((blockId: string) => act("continue", { block_id: blockId }), [act]);

  const sendText = useCallback(
    async (text: string) => {
      const current = stateRef.current;
      if (current?.waiting === "open" && current.block_id) {
        return act("answer", { block_id: current.block_id, text });
      }
      return act("message", { text });
    },
    [act],
  );

  const grade = useCallback(
    (blockId: string, answers: Record<string, string>, gradeAttempt: "first" | "retry") =>
      blockAction<GradeResult>("grade", { block_id: blockId, answers, attempt: gradeAttempt }),
    [blockAction],
  );

  const spokenTurn = useCallback(
    (blockId: string, phase: number, transcript: string, history: Array<{ role: "assistant" | "user"; content: string }>) =>
      blockAction<SpokenTurn>("spoken_turn", { block_id: blockId, phase, transcript, history }),
    [blockAction],
  );

  const spokenFinish = useCallback(
    (blockId: string, transcripts: Record<string, string>) =>
      blockAction<SpokenSummary>("spoken_finish", { block_id: blockId, transcripts }),
    [blockAction],
  );

  const writingFeedback = useCallback(
    (blockId: string, text: string, stage: "first" | "rewrite") =>
      blockAction<WritingFeedback>("writing", { block_id: blockId, text, stage }),
    [blockAction],
  );

  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  const dismissActionFailed = useCallback(() => setActionFailed(false), []);

  return {
    events,
    state,
    busy,
    failed,
    actionFailed,
    dismissActionFailed,
    retry,
    continueBlock,
    sendText,
    grade,
    spokenTurn,
    spokenFinish,
    writingFeedback,
  };
}
