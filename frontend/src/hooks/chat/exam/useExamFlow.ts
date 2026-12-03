/**
 * src/hooks/chat/exam/useExamFlow.ts
 *
 * Fluxo do exame de nível: quatro módulos (Listening, Reading & Use of
 * English, Writing e Speaking), cada um com mensagens no chat, ecrã de
 * confirmação, exercícios com tempo limite e pontuação no backend. As
 * pontuações não aparecem no chat; o resultado final aparece num modal.
 *
 * Sequência:
 * 1. Ao abrir a rota, a introdução do primeiro módulo é mostrada sem
 *    criar sessão.
 * 2. O primeiro "I'm ready" pede fullscreen, cria a sessão
 *    (POST /api/exam/start/), liga o guard de integridade e inicia o
 *    temporizador.
 * 3. `handleSubmit` pontua o módulo e carrega o seguinte, que volta ao
 *    ecrã de confirmação.
 * 4. Depois do último módulo, POST /api/exam/complete/ devolve o resultado.
 *
 * Organização:
 * - `examTypes.ts`: tipos públicos;
 * - `examMessages.ts`: textos, prompts e contexto de lição;
 * - `examRequests.ts`: pedidos de pontuação e conclusão;
 * - `useExamIntro.ts`: mensagens antes de cada módulo;
 * - `useExamResume.ts`: arranque e resultado pendente;
 * - `../assessment/`: gravação de respostas, marcadores de sessão e
 *   utilitários comuns às avaliações.
 *
 * O temporizador (`useModuleTimer`) e as reproduções de áudio
 * (`useAudioPlays`) são criados pelo componente, que mostra os seus
 * valores, e passados a este hook, que os controla.
 */

import { useState, useEffect, useRef, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { usePWA, hasFullscreenAPI } from "../../pwa/usePWA";
import { useAssessmentGuard } from "../assessment/useAssessmentGuard";
import type { AbandonReason } from "../assessment/useAssessmentGuard";
import { notifyLevelUpdated } from "../../dashboard/shared/useProfileSync";
import { MODAL_LOADING_DURATION } from "../../../components/common/Modal";
import {
  markExamSessionStarted,
  clearExamSessionStarted,
  markExamResultPending,
} from "../assessment/assessmentSessionStorage";
import type { LessonContext } from "../../../types";
import { translate } from "../../../i18n/translate";
import { getModuleDuration } from "../../../lib/examDurations";
import { delay, fetchWithRetry } from "../assessment/assessmentUtils";
import { useAnswersPersistence } from "../assessment/useAnswersPersistence";
import { buildExamLessonContext, getNextModule } from "./examMessages";
import { completeExam, scoreExamModule } from "./examRequests";
import { useExamIntro } from "./useExamIntro";
import { useExamResume } from "./useExamResume";
import type {
  ExamExercise,
  ExamFlowParams,
  ExamFlowReturn,
  ExamFlowStep,
  ExamResultData,
} from "./examTypes";
import type { ReadyGateOutcome } from "../../../components/chat/ReadyGate";

/** Gere o fluxo completo do exame de nível. */
export function useExamFlow({
  isExamMode,
  level,
  variant,
  module = "listening",
  setMessages,
  setIsLoading,
  callLLM,
  chatMode,
  unitId,
  firstName = "",
  timer,
  resetAudioPlays,
}: ExamFlowParams): ExamFlowReturn {
  const navigate = useNavigate();
  const authFetch = useAuthFetch();

  const [sessionId, setSessionId] = useState<number | null>(null);
  /** Módulo em curso; muda a cada `beginModule`. */
  const [currentModule, setCurrentModule] = useState(module);
  const [examStep, setExamStep] = useState<ExamFlowStep>("idle");
  const [examLessonContext, setExamLessonContext] =
    useState<LessonContext | null>(null);
  const [examExercises, setExamExercises] = useState<ExamExercise[]>([]);
  const [examAnswers, setExamAnswers] = useState<Record<string, string>>({});
  const [showSubmitModal, setShowSubmitModal] = useState(false);
  const [timeExpired, setTimeExpired] = useState(false);
  const [currentExerciseIndex, setCurrentExerciseIndex] = useState(0);
  const [examResult, setExamResult] = useState<ExamResultData | null>(null);
  const [showCalculatingResults, setShowCalculatingResults] = useState(false);

  /** Pontuação de cada módulo já submetido, usada no resultado final. */
  const moduleScoresRef = useRef<Record<string, number>>({});

  /**
   * true quando o aluno pediu para sair com o arranque do primeiro módulo
   * ainda no ar. O arranque pede o fullscreen e só depois espera pela resposta
   * que cria a sessão; nesse intervalo não há `sessionId` para cancelar, e sem
   * esta marca a sessão chegava depois da saída, montava-se no ecrã e a saída
   * de fullscreen que o aluno já tinha feito era lida como fuga. Com ela, o
   * arranque desiste ao voltar e cancela a sessão no servidor.
   */
  const exitRequestedRef = useRef(false);

  const { timerSeconds, startTimer, stopTimer, resetTimer } = timer;

  const [isAbandoned, setIsAbandoned] = useState(false);
  const [abandonReason, setAbandonReason] = useState<AbandonReason | null>(
    null,
  );

  /**
   * true desde a criação da sessão até à conclusão ou ao abandono. Liga o
   * guard no exame e mantém-no ligado nos ecrãs entre módulos, onde
   * `examStep` não é "exercises".
   */
  const [examTrulyStarted, setExamTrulyStarted] = useState(false);

  /** Chamado pelo guard quando detecta saída de fullscreen, de separador ou da página. */
  const handleAbandoned = useCallback(
    (reason: AbandonReason) => {
      setIsAbandoned(true);
      setAbandonReason(reason);
      setExamTrulyStarted(false);
      clearExamSessionStarted(level);
      stopTimer();
      setExamStep("submitted");
      setMessages([]);
    },
    [level, stopTimer, setMessages],
  );

  const { environment } = usePWA();

  const { requestFullscreen, fullscreenAvailable, arm, abandonOnExit } = useAssessmentGuard({
    active: isExamMode && examTrulyStarted,
    sessionId,
    sessionType: "exam",
    onAbandoned: handleAbandoned,
  });

  /** true depois de `startExam` correr, para a introdução só ser mostrada uma vez. */
  const hasInitialized = useRef(false);

  const { showModuleIntro, showModuleTransition } = useExamIntro({
    level,
    variant,
    chatMode,
    unitId,
    firstName,
    setMessages,
    setIsLoading,
    callLLM,
    setCurrentModule,
    setExamStep,
    setExamLessonContext,
    resetTimer,
    authFetch,
  });

  /**
   * Carrega os exercícios de um módulo com POST /api/exam/start/.
   * Sem `sid`, cria a sessão e entra logo nos exercícios (a introdução já
   * foi mostrada). Com sessão, mostra as regras do módulo e fica no ecrã de
   * confirmação. Em período de espera, volta ao dashboard.
   */
  const beginModule = useCallback(
    async (mod: string, sid: number | null) => {
      setCurrentModule(mod);
      setExamStep("loading");
      setIsLoading(true);
      setCurrentExerciseIndex(0);
      setExamAnswers({});
      resetAudioPlays();

      try {
        const res = await fetchWithRetry(() =>
          authFetch("/api/exam/start/", {
            method: "POST",
            // environment/fullscreen: registo do ambiente do browser na
            // sessão (api/models/exam/session.py:client_environment).
            json: {
              level, variant, module: mod, session_id: sid,
              environment, fullscreen: hasFullscreenAPI(),
            },
          }),
        );
        const data = await res.json();
        if (!res.ok) {
          // O período de espera tem um erro próprio, para o catch o
          // distinguir das restantes falhas.
          if (data.code === "exam_cooldown") {
            const cooldownErr = new Error(data.message ?? "exam_cooldown");
            cooldownErr.name = "ExamCooldownError";
            throw cooldownErr;
          }
          // O exame está aberto noutro separador ou noutro dispositivo. Não é
          // período de espera nem falha: não foi gasta tentativa nenhuma, e a
          // que está aberta continua onde estava.
          if (data.code === "exam_in_progress") {
            const openErr = new Error(data.message ?? "exam_in_progress");
            openErr.name = "ExamAlreadyOpenError";
            throw openErr;
          }
          throw new Error(data.message ?? "Failed to start exam");
        }

        const { session_id, lesson_context } = data;

        // O aluno saiu enquanto este pedido estava no ar: a sessão existe
        // agora no servidor, mas ninguém a vai fazer. Cancela-se com o mesmo
        // motivo da saída e não se toca no ecrã — deixá-la aberta fazia com
        // que a entrada seguinte a reaproveitasse, com o tempo do módulo já
        // a correr desde esta.
        if (exitRequestedRef.current) {
          exitRequestedRef.current = false;
          if (!sid && session_id) {
            try {
              await authFetch("/api/exam/abandon/", {
                method: "POST",
                keepalive: true,
                json: { session_id, type: "exam", reason: "manual_exit" },
              });
            } catch {
              // Sem rede, fica para o varrimento das sessões em aberto.
            }
          }
          return;
        }

        if (!sid) setSessionId(session_id);

        const exercises: ExamExercise[] = lesson_context?.exercises ?? [];
        setExamExercises(exercises);

        const ctx: LessonContext = buildExamLessonContext(level, variant, mod, lesson_context);
        setExamLessonContext(ctx);

        const newTotal = getModuleDuration(mod, level) * 60;
        // O backend devolve o tempo que falta no módulo: menos do que o total
        // quando o início reaproveita uma sessão acabada de criar. O valor é
        // preso entre 0 e o total — um time_remaining negativo (tempo já
        // esgotado no servidor) mostraria um cronómetro negativo.
        resetTimer(
          newTotal,
          Math.max(0, Math.min(newTotal, data.time_remaining ?? newTotal)),
        );
        setIsLoading(false);

        if (!sid) {
          // Primeiro módulo: a sessão passa a existir aqui. A marca de
          // sessão iniciada faz com que um refresh a partir deste ponto
          // leve ao dashboard em vez de recomeçar.
          setMessages([]);
          setExamStep("exercises");
          setExamTrulyStarted(true);
          arm();
          markExamSessionStarted(level);
          startTimer();
          return;
        }

        await showModuleTransition(mod, exercises, ctx);
      } catch (err) {
        console.error("useExamFlow — beginModule failed:", err);
        const isCooldown =
          err instanceof Error && err.name === "ExamCooldownError";

        // Em período de espera não há nova tentativa possível; o cartão do
        // exame no dashboard mostra quando volta a estar disponível.
        if (isCooldown) {
          navigate("/dashboard/lessons", { replace: true });
          return;
        }

        const alreadyOpen =
          err instanceof Error && err.name === "ExamAlreadyOpenError";

        setExamStep("error");
        setMessages([
          {
            id: Date.now(),
            text: translate(
              alreadyOpen ? "assessmentAlreadyOpen" : "examStartFailed",
            ),
            sender: "ai",
          },
        ]);
      } finally {
        setIsLoading(false);
      }
    },
    [
      level,
      variant,
      setMessages,
      setIsLoading,
      navigate,
      startTimer,
      resetTimer,
      resetAudioPlays,
      showModuleTransition,
      authFetch,
      arm,
      environment,
    ],
  );

  /** Mostra a introdução do primeiro módulo, uma única vez por montagem. */
  const startExam = useCallback(async () => {
    if (hasInitialized.current) return;
    hasInitialized.current = true;
    await showModuleIntro(module);
  }, [module, showModuleIntro]);

  useExamResume({
    isExamMode,
    level,
    examStep,
    startExam,
    setExamResult,
    setExamStep,
  });

  const handleReadyOption = useCallback(
    async (option: "ready" | "more_time"): Promise<ReadyGateOutcome> => {
      // "Give me a moment": nada muda no ecrã. A resposta do bot é desenhada
      // pelo `ReadyGate`, por baixo dos botões, que ficam onde estão.
      if (option === "more_time") return "more_time";

      if (!sessionId) {
        // Primeiro módulo: pede fullscreen (quando suportado) e cria a sessão.
        if (fullscreenAvailable) {
          const ok = await requestFullscreen();
          if (!ok) return "fullscreen_refused";
        }
        // O chat é limpo pelo `beginModule`: o módulo começa com o ecrã só
        // para os exercícios.
        await beginModule(currentModule, null);
        return "started";
      }

      // Módulos seguintes: os exercícios já foram carregados por
      // beginModule e o guard continua activo.
      setMessages([]);
      setExamStep("exercises");
      startTimer();
      return "started";
    },
    [
      sessionId,
      currentModule,
      beginModule,
      setMessages,
      startTimer,
      fullscreenAvailable,
      requestFullscreen,
    ],
  );

  /** Grava a resposta de uma pergunta; a chave já vem composta pelo componente do exercício. */
  const setExamAnswer = useCallback((questionKey: string, answer: string) => {
    setExamAnswers((prev) => ({ ...prev, [questionKey]: answer }));
  }, []);

  const saveAnswers = useAnswersPersistence({
    endpoint: "/api/exam/answers/",
    sessionId,
    answers: examAnswers,
    currentModule,
    currentExerciseIndex,
    isAnswering: examStep === "exercises",
    authFetch,
  });

  /**
   * true enquanto `handleSubmit` está a correr. Impede uma segunda submissão
   * do mesmo módulo (duplo clique, ou clique no instante em que o tempo
   * esgota e a submissão automática já começou).
   */
  const isSubmittingRef = useRef(false);

  const handleSubmit = useCallback(async () => {
    if (isSubmittingRef.current) return;
    isSubmittingRef.current = true;
    setShowSubmitModal(false);
    stopTimer();
    setExamStep("submitted");
    setIsLoading(true);
    // Sem exercícios, a barra de navegação do módulo não aparece durante a
    // transição para o módulo seguinte.
    setExamExercises([]);
    setCurrentExerciseIndex(0);

    try {
      const moduleScore = await scoreExamModule(
        authFetch,
        sessionId,
        currentModule,
        examAnswers,
      );

      moduleScoresRef.current[currentModule] = moduleScore;

      const nextMod = getNextModule(currentModule);
      if (nextMod) {
        await delay();
        await beginModule(nextMod, sessionId);
      } else {
        // Último módulo: o modal "a calcular resultados" aparece antes do
        // pedido de conclusão e fica visível pelo menos
        // MODAL_LOADING_DURATION.
        setMessages([]);
        setShowCalculatingResults(true);
        const calcStartedAt = Date.now();

        const completeData = await completeExam(authFetch, sessionId);
        // O exame está concluído no servidor: o guard desliga-se, para que
        // sair do fullscreen ou mudar de separador no modal de resultado
        // não seja tratado como abandono.
        setExamTrulyStarted(false);

        const scores = moduleScoresRef.current;
        const result: ExamResultData = {
          passed: completeData.passed,
          percentage: completeData.percentage,
          nextLevel: completeData.next_level ?? null,
          listeningScore: scores["listening"] ?? null,
          readingScore: scores["reading_use_of_english"] ?? null,
          writingScore: scores["writing"] ?? null,
          speakingScore: scores["speaking"] ?? null,
          cambridgeScaleScore: completeData.cambridge_scale_score ?? 0,
          certifiedLevel: completeData.certified_level ?? null,
          reachedTargetLevel: completeData.reached_target_level ?? false,
          detailedFeedbackAvailable: completeData.feedback_available ?? false,
        };

        const elapsed = Date.now() - calcStartedAt;
        if (elapsed < MODAL_LOADING_DURATION) {
          await delay(MODAL_LOADING_DURATION - elapsed);
        }
        setShowCalculatingResults(false);
        setExamResult(result);
        markExamResultPending(level, result);

        if (result.passed && result.nextLevel) {
          notifyLevelUpdated({
            newLevel: result.nextLevel,
            previousLevel: level,
          });
        }

        setExamStep("submitted");
      }
    } catch (err) {
      console.error("[Exam] Submit failed:", err);
      setShowCalculatingResults(false);
      setExamStep("error");
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now(),
          text: translate("examSubmitFailed"),
          sender: "ai",
        },
      ]);
    } finally {
      setIsLoading(false);
      isSubmittingRef.current = false;
    }
  }, [
    examAnswers,
    sessionId,
    currentModule,
    level,
    stopTimer,
    beginModule,
    setMessages,
    setIsLoading,
    authFetch,
  ]);

  // Tempo esgotado: com o step em "exercises" e o temporizador em 0,
  // submete o módulo uma única vez e mostra o aviso. A marca é reposta
  // quando o step sai de "exercises".
  /** true depois da submissão automática do módulo actual. */
  const hasAutoSubmittedRef = useRef(false);
  useEffect(() => {
    if (examStep !== "exercises") {
      hasAutoSubmittedRef.current = false;
      return;
    }
    if (timerSeconds > 0 || hasAutoSubmittedRef.current) return;
    hasAutoSubmittedRef.current = true;
    setTimeExpired(true);
    void handleSubmit();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [timerSeconds, examStep]);

  const dismissTimeExpired = useCallback(() => setTimeExpired(false), []);

  const uniqueExerciseParts = Array.from(
    new Set(examExercises.map((e) => e.exercise_number)),
  ).sort((a, b) => a - b);

  const showPreviousExercise = useCallback(() => {
    setCurrentExerciseIndex((prev) => Math.max(0, prev - 1));
  }, []);

  const showNextExercise = useCallback(() => {
    const next = Math.min(
      currentExerciseIndex + 1,
      uniqueExerciseParts.length - 1,
    );
    saveAnswers(currentExerciseIndex);
    setCurrentExerciseIndex(next);
  }, [currentExerciseIndex, uniqueExerciseParts.length, saveAnswers]);

  /**
   * Saída pedida pelo aluno no X do cabeçalho, já confirmada no modal.
   *
   * Devolve true quando tomou conta da saída — há sessão, logo há tentativa a
   * cancelar e aviso de cancelamento a mostrar — e false quando não há nada
   * criado: aí a saída segue o caminho normal, sem aviso nenhum. Um arranque
   * ainda no ar fica marcado, para ser cancelado quando a sessão chegar.
   */
  const abandonOnManualExit = useCallback(async (): Promise<boolean> => {
    if (sessionId === null) {
      exitRequestedRef.current = true;
      return false;
    }
    await abandonOnExit();
    return true;
  }, [sessionId, abandonOnExit]);

  return {
    sessionId,
    currentModule,
    examStep,
    examLessonContext,
    examExercises,
    currentExerciseIndex,
    uniqueExerciseParts,
    showNextExercise,
    showPreviousExercise,
    examAnswers,
    setExamAnswer,
    handleReadyOption,
    handleSubmit,
    showSubmitModal,
    setShowSubmitModal,
    timeExpired,
    dismissTimeExpired,
    isAbandoned,
    abandonReason,
    abandonOnExit: abandonOnManualExit,
    examResult,
    showCalculatingResults,
  };
}
