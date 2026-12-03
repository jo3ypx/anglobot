/**
 * src/hooks/chat/useChatSession.ts
 *
 * Contexto da sessão de chat derivado do URL e do estado da navegação: modo
 * (lição, free talk, placement, exame, Progress Check, aula de exercícios do
 * Practice), ids da unidade e do
 * step, variante, revisão e prática. Nas lições, busca o contexto do step
 * (GET /api/roadmap/unit/:unitId/step/:stepId/). Depois de um reload,
 * redirecciona o exame e o Progress Check com sessão iniciada para o
 * dashboard.
 */
import { useState, useEffect, useRef } from "react";
import { useLocation, useParams, useNavigate } from "react-router-dom";
import { useAuthFetch } from "../auth/useAuthFetch";
import type {
  ChatInteractionMode,
  ChatHeaderMode,
  ChatLocationState,
  LessonContext,
} from "../../types";
import {
  getExamResultPending,
  hasExamSessionStarted,
  getProgressCheckResultPending,
  hasProgressCheckSessionStarted,
  isReloadOfPath,
} from "./assessment/assessmentSessionStorage";

/* ─── TYPES ────────────────────────────────────────────────────────────────── */

/** O que a `ChatInterface` passa ao hook a partir das suas próprias props. */
export interface ChatSessionProps {
  /** true na rota do teste de nivelamento; decide o `headerMode` "assessment". */
  isAssessmentMode?: boolean;
  /** true na rota do exame de nível; soma-se ao `purpose` na derivação de `isExamMode`. */
  examMode?: boolean;
  /** Step a usar em vez do `:stepId` do URL; ganha a qualquer outra origem. */
  stepId?: string;
  /** Contexto do step já pronto; com ele o hook nunca faz o pedido do contexto. */
  lessonContext?: LessonContext;
  /**
   * Para que serve esta instância da `ChatInterface`: "placement", "lesson",
   * "progress_check", "level_exam", "free-talk" ou "practice-bank".
   */
  purpose?: string;
}

/** O contexto da sessão que a `ChatInterface` distribui pelos restantes hooks. */
export interface ChatSessionReturn {
  /* IDENTIFICADORES */
  /** Código da unidade (ex.: "B1_U1"); null fora das lições e do Progress Check. */
  unitId: string | null;
  /** Step em curso; "progress_check" na rota do Progress Check, null no free talk. */
  activeStepId: string | null;
  /** Nível da avaliação (ex.: "B1"); null fora do exame de nível. */
  level: string | null;

  /* SINALIZADORES DE MODO */
  /** true no exame de nível. */
  isExamMode: boolean;
  /** true no teste de nivelamento, tal como veio nas props. */
  isAssessmentMode: boolean;
  /** true numa lição do roadmap: há step activo e nenhum dos outros modos. */
  isLessonMode: boolean;
  /** true no Progress Check, pela rota ou pelo step "progress_check". */
  isProgressCheck: boolean;
  /** true ao reabrir uma lição já concluída: o step fica só de leitura. */
  isReviewMode: boolean;
  /** true na conversa livre aberta a partir do Practice. */
  isPracticeMode: boolean;
  /** Assunto da conversa vindo de conteúdo guardado; undefined sem ele. */
  discussionTopic: string | undefined;
  /** true na conversa livre: sem step, sem avaliação e sem banco de exercícios. */
  isFreeTalk: boolean;
  /** Aula de exercícios de um cartão do Practice (/practice/:skill/exercises). */
  isPracticeBank: boolean;

  /* MODOS */
  /** Modo enviado ao /api/chat/ (free talk, abertura do placement, exame e Progress Check). */
  chatMode: ChatInteractionMode;
  /** Modo que o `ChatHeader` usa para decidir o que mostra na barra de cima. */
  headerMode: ChatHeaderMode;

  /* DADOS DA LIÇÃO */
  /** Título mostrado no cabeçalho do chat. */
  lessonName: string;
  // Número da unidade dentro do nível, lido do estado da navegação
  // (ChatLocationState.unitOrder); null quando não foi enviado. Usado nas
  // mensagens do bot do Progress Check.
  unitOrder: number | null;
  /** Contexto do step; null enquanto não chegou e fora das lições. */
  lessonContext: LessonContext | null;
  /** true enquanto o pedido do contexto do step está a decorrer. */
  contextLoading: boolean;
  /** O step não carregou (sem guião, `404`, ou falha de rede): a página diz e leva ao roadmap. */
  contextFailed: boolean;
  /** Variante de inglês da sessão, lida do estado da navegação. */
  variant: "UK" | "US";

  /** O estado da navegação tal como veio, para quem precise de campos que o hook não deriva. */
  locationState: ChatLocationState | null;
}

/* ─── HOOK ─────────────────────────────────────────────────────────────────── */

/**
 * Deriva o contexto da sessão de chat do URL, do estado da navegação e das
 * props, e busca o contexto do step quando está numa lição.
 */
export function useChatSession({
  isAssessmentMode = false,
  examMode = false,
  stepId: stepIdProp,
  lessonContext: lessonContextProp,
  purpose = "free-talk",
}: ChatSessionProps): ChatSessionReturn {
  const navigate = useNavigate();
  const location = useLocation();
  const authFetch = useAuthFetch();

  // Params das novas rotas
  const {
    unitId: unitIdParam,
    stepId: stepIdParam,
    level: levelParam,
  } = useParams<{ unitId?: string; stepId?: string; level?: string }>();

  /* ─── REDIRECT APÓS RELOAD ──────────────────────────────────────────────── */
  useEffect(() => {
    const path = location.pathname;
    // Só conta o refresh desta página: depois de um refresh em qualquer
    // outra, o tipo de navegação do browser continua a dizer "reload" para o
    // resto da vida do separador (ver isReloadOfPath).
    if (!isReloadOfPath(path)) return;

    if (path.startsWith("/level-exam/")) {
      // Só redirecciona com uma sessão de exame real para o nível e sem
      // resultado pendente. Antes da sessão, a introdução volta a ser
      // mostrada (hooks/chat/exam/useExamIntro.ts); com resultado pendente,
      // o modal de resultado é reposto (hooks/chat/exam/useExamResume.ts).
      const levelFromPath = path.split("/")[2] ?? "";
      if (
        hasExamSessionStarted(levelFromPath) &&
        !getExamResultPending(levelFromPath)
      ) {
        navigate("/dashboard/lessons", { replace: true });
      }
    } else if (path.startsWith("/progress-check/")) {
      // Como no exame: só redirecciona com sessão iniciada e sem resultado
      // pendente; antes disso, o reload recomeça o chat.
      const unitCodeFromPath = path.split("/")[2] ?? "";
      if (
        hasProgressCheckSessionStarted(unitCodeFromPath) &&
        !getProgressCheckResultPending(unitCodeFromPath)
      ) {
        navigate("/dashboard/lessons", { replace: true });
      }
    }
    // /onboarding/placement, /lesson/* e /practice/free-talk ficam na mesma
    // página, sem redirecção: o chat reabre pela explicação.
    //
    // O teste de nivelamento não tem para onde mandar o aluno — o dashboard
    // está atrás da configuração, que é o que ele está a fazer — e a chave
    // `anglobot_onboarding` sobrevive ao refresh, por isso o PlacementGuard
    // (App.tsx) deixa-o entrar outra vez. Um refresh a meio do teste perde as
    // respostas em memória e começa uma sessão nova; a antiga fica órfã na
    // cache do servidor e expira sem deixar registo
    // (backend: services/placement/placement_session.py, placement_abandon).
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  /* ─── LOCATION STATE (compatibilidade) ─────────────────────────────────── */
  const locationState = (location.state as ChatLocationState | null) ?? null;

  /* ─── DERIVAR CONTEXTO DO URL ───────────────────────────────────────────── */
  // As rotas são /lesson/:unitId/:stepId, /progress-check/:unitId e
  // /level-exam/:level. O contexto sai todo do URL; o locationState não decide
  // nada que seja essencial.

  const isExamMode =
    examMode ||
    purpose === "level_exam" ||
    location.pathname.startsWith("/level-exam/");

  const isProgressCheckFromUrl =
    location.pathname.startsWith("/progress-check/");

  const unitId = unitIdParam ?? locationState?.unitId ?? null;
  const level = levelParam ?? locationState?.level ?? null;

  const activeStepId =
    stepIdProp ??
    stepIdParam ??
    (isProgressCheckFromUrl ? "progress_check" : null) ??
    locationState?.stepId ??
    null;

  const isProgressCheck =
    activeStepId === "progress_check" || isProgressCheckFromUrl;

  // Revisão de uma lição concluída (ChatLocationState.reviewMode): o step só
  // de leitura, com a conversa gravada pelo motor das lições. Só nas lições.
  const isReviewMode = locationState?.reviewMode === true;
  // Conversa livre aberta a partir do Practice (ChatLocationState.practiceMode).
  const isPracticeMode = locationState?.practiceMode === true;
  const discussionTopic = locationState?.discussionTopic;

  // Aula dos exercícios do banco: o exercício e a correcção são do código e a
  // conversa passa por POST /api/practice/bank/lesson-turn/, não pelo chat
  // das lições (hooks/chat/practice_bank/usePracticeBankLesson.ts).
  const isPracticeBank =
    purpose === "practice-bank" &&
    !isAssessmentMode &&
    !isExamMode &&
    !isProgressCheck &&
    !activeStepId;

  const isFreeTalk =
    purpose === "free-talk" &&
    !isAssessmentMode &&
    !isExamMode &&
    !isProgressCheck &&
    !activeStepId;

  const isLessonMode =
    !isAssessmentMode &&
    !isExamMode &&
    !isProgressCheck &&
    !isFreeTalk &&
    !!activeStepId;

  // Variante — do locationState ou profile (default UK)
  const variant = (locationState?.variant ?? "UK") as "UK" | "US";

  /* ─── MODE RESOLUTION ───────────────────────────────────────────────────── */
  // As lições não passam pelo /api/chat/ (motor das lições,
  // POST /api/lesson/script/); o placement abre com o modo do free talk.
  const chatMode: ChatInteractionMode = isExamMode
    ? "level_exam"
    : isProgressCheck
      ? "progress_check"
      : "free-talk";

  const headerMode: ChatHeaderMode = isAssessmentMode
    ? "assessment"
    : isExamMode
      ? "exam"
      : isProgressCheck
        ? "progress_check"
        : isLessonMode
          ? "lesson"
          : "free-talk";

  /* ─── LESSON NAME ───────────────────────────────────────────────────────── */
  const lessonName = isAssessmentMode
    ? "English Placement"
    : isExamMode
      ? `${level ?? ""} Level Exam`
      : locationState?.lessonName || (isFreeTalk ? "Free Talk" : "New Lesson");

  const unitOrder = locationState?.unitOrder ?? null;

  /* ─── LESSON CONTEXT FETCH ──────────────────────────────────────────────── */
  // Com discussionTopic (free talk aberto a partir de conteúdo guardado), o
  // lessonContext começa com topic_hint, que vai em todas as mensagens da
  // conversa. Nas lições, o contexto vem do pedido abaixo.
  const [lessonContext, setLessonContext] = useState<LessonContext | null>(
    lessonContextProp ??
      (discussionTopic
        ? ({
            unitTitle: "",
            topic: "",
            cefr: "",
            variant,
            topic_hint: discussionTopic,
          } as LessonContext)
        : null),
  );
  const [contextLoading, setContextLoading] = useState(false);
  const [contextFailed, setContextFailed] = useState(false);
  // Último step cujo contexto foi pedido. O contexto é por step e o
  // componente não é desmontado quando só o :stepId muda, por isso o pedido
  // repete-se sempre que o step activo é outro.
  const lastFetchedStepRef = useRef<string | null>(
    lessonContextProp ? (activeStepId ?? null) : null,
  );

  useEffect(() => {
    if (!isLessonMode || !unitId || !activeStepId) return;
    if (lessonContextProp) return; // prop explícita sempre ganha, nunca busca
    if (lastFetchedStepRef.current === activeStepId) return;

    let cancelled = false;
    // O cleanup repõe o step anterior em lastFetchedStepRef: se o efeito for
    // cancelado antes da resposta (ex: montagem dupla do StrictMode), a
    // invocação seguinte volta a fazer o pedido.
    const previousFetchedStep = lastFetchedStepRef.current;
    lastFetchedStepRef.current = activeStepId;

    const load = async () => {
      setContextLoading(true);
      setContextFailed(false);
      try {
        // Resposta de lesson_context_get (backend), usada tal como vem.
        const r = await authFetch(
          `/api/roadmap/unit/${unitId}/step/${activeStepId}/?variant=${variant}`,
        );
        if (!r.ok) {
          // Um step sem guião (404) ou um erro do servidor: a página diz que a
          // lição não carregou, em vez de ficar vazia.
          if (!cancelled) {
            setContextLoading(false);
            setContextFailed(true);
          }
          return;
        }
        const ctx = (await r.json()) as LessonContext;
        if (cancelled) return;
        setLessonContext(ctx);
      } catch (err) {
        console.error("useChatSession: falha ao carregar lessonContext", err);
        if (!cancelled) setContextFailed(true);
      } finally {
        if (!cancelled) setContextLoading(false);
      }
    };

    load();
    return () => {
      cancelled = true;
      if (lastFetchedStepRef.current === activeStepId) {
        lastFetchedStepRef.current = previousFetchedStep;
      }
    };
  }, [isLessonMode, unitId, activeStepId, variant, lessonContextProp, authFetch]);

  /* ─── RETURN ────────────────────────────────────────────────────────────── */
  return {
    unitId,
    activeStepId,
    level,
    isExamMode,
    isAssessmentMode,
    isLessonMode,
    isProgressCheck,
    isReviewMode,
    isPracticeMode,
    discussionTopic,
    isFreeTalk,
    isPracticeBank,
    chatMode,
    headerMode,
    lessonName,
    unitOrder,
    lessonContext,
    contextLoading,
    contextFailed,
    variant,
    locationState,
  };
}
