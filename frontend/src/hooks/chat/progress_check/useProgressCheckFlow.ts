/**
 * src/hooks/chat/progress_check/useProgressCheckFlow.ts
 *
 * Fluxo do Progress Check de uma unidade: quatro módulos (Listening,
 * Reading & Use of English, Writing e Speaking), cada um com introdução
 * no chat, ecrã de confirmação, exercícios com tempo limite e pontuação.
 *
 * Sequência:
 * 1. `start` mostra a introdução do primeiro módulo, sem criar sessão.
 * 2. O primeiro "I'm ready" pede fullscreen, cria a sessão
 *    (POST /api/progress-check/start/), liga o guard de integridade e
 *    inicia o temporizador.
 * 3. `advanceModule` pontua o módulo (POST /score-module/) e carrega o
 *    seguinte, que volta ao ecrã de confirmação.
 * 4. Depois do último módulo, POST /complete/ devolve o resultado final.
 *
 * Organização:
 * - `progressCheckTypes.ts`: tipos públicos;
 * - `progressCheckMessages.ts`: textos e prompts;
 * - `useProgressCheckIntro.ts`: mensagens antes de cada módulo;
 * - `useProgressCheckResume.ts`: arranque e resultado pendente;
 * - `../assessment/`: gravação de respostas, marcadores de sessão e
 *   utilitários comuns às avaliações.
 *
 * O temporizador (`useModuleTimer`) e as reproduções de áudio
 * (`useAudioPlays`) são criados pelo componente, que mostra os seus
 * valores, e passados a este hook, que os controla.
 */
import { useState, useCallback, useEffect, useRef } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { usePWA, hasFullscreenAPI } from "../../pwa/usePWA";
import { useAssessmentGuard } from "../assessment/useAssessmentGuard";
import type { AbandonReason } from "../assessment/useAssessmentGuard";
import { notifyUnitCompleted } from "../../dashboard/shared/useProfileSync";
import type { ProgressCheckExercise } from "../../../components/chat/assessment/progress_check/ProgressCheckExercise";
import {
  getProgressCheckModuleDuration,
  PROGRESS_CHECK_MODULE_ORDER,
} from "../../../lib/progressCheckDurations";
import {
  markProgressCheckResultPending,
  markProgressCheckSessionStarted,
  clearProgressCheckSessionStarted,
} from "../assessment/assessmentSessionStorage";
import { fetchWithRetry } from "../assessment/assessmentUtils";
import { useAnswersPersistence } from "../assessment/useAnswersPersistence";
import { useProgressCheckIntro } from "./useProgressCheckIntro";
import { useProgressCheckResume } from "./useProgressCheckResume";
import type {
  ProgressCheckFlowParams,
  ProgressCheckFlowReturn,
  ProgressCheckFlowStep,
  ProgressCheckResult,
} from "./progressCheckTypes";
import { translate } from "../../../i18n/translate";
import { MODULE_LABEL_KEYS } from "../../../lib/assessmentModules";
import type { ReadyGateOutcome } from "../../../components/chat/ReadyGate";

/** Gere o fluxo completo do Progress Check de uma unidade. */
export function useProgressCheckFlow({
  isProgressCheckMode,
  unitCode,
  variant,
  level,
  unitLabel,
  unitOrder,
  setMessages,
  setIsLoading,
  callLLM,
  chatMode,
  unitId,
  firstName = "",
  moduleOrder = PROGRESS_CHECK_MODULE_ORDER,
  timer,
  resetAudioPlays,
}: ProgressCheckFlowParams): ProgressCheckFlowReturn {
  const authFetch = useAuthFetch();

  const [step, setStep] = useState<ProgressCheckFlowStep>("idle");
  const [sessionId, setSessionId] = useState<number | null>(null);
  /** Posição do módulo actual em `moduleOrder`. */
  const [moduleIndex, setModuleIndex] = useState(0);
  const [exercises, setExercises] = useState<ProgressCheckExercise[]>([]);
  const [currentExerciseIndex, setCurrentExerciseIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [cooldownUntil, setCooldownUntil] = useState<string | null>(null);
  const [result, setResult] = useState<ProgressCheckResult | null>(null);
  const [timeExpired, setTimeExpired] = useState(false);

  const onSelect = useCallback((questionKey: string, value: string) => {
    setAnswers((prev) => ({ ...prev, [questionKey]: value }));
  }, []);

  const currentModule = moduleOrder[moduleIndex] ?? null;

  const { timerSeconds, startTimer, stopTimer, resetTimer } = timer;

  /**
   * true desde a criação da sessão até à conclusão ou ao abandono. Liga o
   * guard de integridade e mantém-no ligado nos ecrãs entre módulos, onde
   * `step` não é "exercises".
   */
  const [progressCheckTrulyStarted, setProgressCheckTrulyStarted] = useState(false);

  const [abandonReason, setAbandonReason] = useState<AbandonReason | null>(null);

  /**
   * Nível a usar nas durações dos módulos.
   *
   * A rota do Progress Check é `/progress-check/:unitId` e não traz nível, por
   * isso o `level` pode chegar aqui vazio. Quando chegava, a procura na tabela
   * das durações falhava e caía no valor de recurso de 15 minutos: o
   * cronómetro ficava com um total de 900 segundos e segundos restantes certos
   * (o servidor conta-os pela duração verdadeira), e a barra nascia a 60% com o
   * mostrador a marcar o tempo todo. O código da unidade começa pelo nível
   * (`A1_U1`), e é de lá que ele sai quando falta.
   */
  const durationLevel = level || unitCode.split("_")[0];

  /**
   * true quando o aluno pediu para sair com o arranque do primeiro módulo
   * ainda no ar. O `beginModule` pede o fullscreen e só depois espera pela
   * resposta que cria a sessão; nesse intervalo não há `sessionId` para
   * cancelar, e sem esta marca a sessão chegava depois da saída, montava-se no
   * ecrã e a saída de fullscreen que o aluno já tinha feito era lida como
   * fuga. Com ela, o arranque desiste ao voltar e cancela no servidor a
   * sessão que acabou de ser criada.
   */
  const exitRequestedRef = useRef(false);

  /**
   * Chamado pelo guard quando detecta saída de fullscreen, de separador ou da
   * página. O step passa a "abandoned" e o modal de abandono é mostrado.
   */
  const handleAbandoned = useCallback((reason: AbandonReason) => {
    stopTimer();
    setProgressCheckTrulyStarted(false);
    clearProgressCheckSessionStarted(unitCode);
    setAbandonReason(reason);
    setStep("abandoned");
    setMessages([]);
  }, [stopTimer, unitCode, setMessages]);

  const { environment } = usePWA();

  const { requestFullscreen, fullscreenAvailable, arm, abandonOnExit } = useAssessmentGuard({
    active: progressCheckTrulyStarted,
    sessionId,
    sessionType: "progress_check",
    onAbandoned: handleAbandoned,
  });

  const { showModuleIntro, showModuleTransition } = useProgressCheckIntro({
    unitCode,
    variant,
    // O nível resolvido, e não o da rota: as mensagens de abertura e de
    // transição anunciam a duração de cada módulo pela mesma tabela do
    // cronómetro, e com o nível vazio anunciavam 15 minutos em todos.
    level: durationLevel,
    unitLabel,
    unitOrder,
    firstName,
    moduleOrder,
    chatMode,
    unitId,
    setMessages,
    setIsLoading,
    callLLM,
    setStep,
    setErrorMessage,
    authFetch,
  });

  /**
   * Carrega os exercícios de um módulo com POST /api/progress-check/start/.
   * Sem `existingSessionId`, cria a sessão e entra logo nos exercícios (a
   * introdução já foi mostrada). Com sessão, mostra as regras do módulo e
   * fica no ecrã de confirmação. As contagens de áudio do módulo anterior
   * são apagadas antes do pedido.
   */
  const beginModule = useCallback(
    async (module: string, existingSessionId: number | null) => {
      setStep("loading");
      setErrorMessage(null);
      resetAudioPlays();
      try {
        const res = await fetchWithRetry(() =>
          authFetch("/api/progress-check/start/", {
            method: "POST",
            // environment/fullscreen: registo do ambiente do browser na
            // sessão (api/models/progress_check/session.py:client_environment).
            json: {
              unit_code: unitCode,
              variant,
              module,
              session_id: existingSessionId,
              environment,
              fullscreen: hasFullscreenAPI(),
            },
          }),
        );

        if (!res.ok) {
          const body = await res.json().catch(() => ({}));
          if (body?.code === "progress_check_cooldown") {
            setCooldownUntil(body?.extra?.next_available ?? null);
            setStep("error");
            setErrorMessage(translate("progressCheckOnCooldown"));
            return;
          }
          // Aberto noutro separador ou noutro dispositivo: não é período de
          // espera, e a tentativa não foi gasta.
          if (body?.code === "progress_check_in_progress") {
            setStep("error");
            setErrorMessage(translate("assessmentAlreadyOpen"));
            return;
          }
          setStep("error");
          setErrorMessage(translate("progressCheckStartFailed"));
          return;
        }

        const data = await res.json();

        // O aluno saiu enquanto este pedido estava no ar: a sessão existe
        // agora no servidor, mas ninguém a vai fazer. Cancela-se com o mesmo
        // motivo da saída e não se toca no ecrã — deixá-la aberta fazia com
        // que a entrada seguinte a reaproveitasse, com o tempo do módulo já
        // a correr desde esta.
        if (exitRequestedRef.current) {
          exitRequestedRef.current = false;
          if (!existingSessionId && data.session_id) {
            try {
              await authFetch("/api/progress-check/abandon/", {
                method: "POST",
                keepalive: true,
                json: {
                  session_id: data.session_id,
                  type: "progress_check",
                  reason: "manual_exit",
                },
              });
            } catch {
              // Sem rede, fica para o varrimento das sessões em aberto.
            }
          }
          return;
        }

        if (!existingSessionId) setSessionId(data.session_id);
        const lessonExercises: ProgressCheckExercise[] =
          data.lesson_context?.exercises ?? [];
        setExercises(lessonExercises);
        setCurrentExerciseIndex(0);
        setAnswers({});
        const newTotal = getProgressCheckModuleDuration(module, durationLevel) * 60;
        // O backend devolve o tempo que falta no módulo: menos do que o total
        // quando o início reaproveita uma sessão acabada de criar. O valor é
        // preso entre 0 e o total — um time_remaining negativo (tempo já
        // esgotado no servidor) mostraria um cronómetro negativo.
        resetTimer(
          newTotal,
          Math.max(0, Math.min(newTotal, data.time_remaining ?? newTotal)),
        );
        setIsLoading(false);

        if (lessonExercises.length === 0) {
          setStep("module_complete");
          return;
        }

        if (!existingSessionId) {
          // Primeiro módulo: a sessão passa a existir aqui. A marca de
          // sessão iniciada faz com que um refresh a partir deste ponto
          // leve ao dashboard em vez de recomeçar.
          setMessages([]);
          setStep("exercises");
          setProgressCheckTrulyStarted(true);
          arm();
          markProgressCheckSessionStarted(unitCode);
          startTimer();
          return;
        }

        await showModuleTransition(module, lessonExercises);
      } catch {
        setStep("error");
        setErrorMessage(translate("progressCheckStartNetworkError"));
      }
    },
    [unitCode, variant, durationLevel, setMessages, setIsLoading, startTimer, resetTimer, resetAudioPlays, showModuleTransition, authFetch, arm, environment],
  );

  const start = useCallback(async () => {
    setModuleIndex(0);
    setSessionId(null);
    setCooldownUntil(null);
    setProgressCheckTrulyStarted(false);
    await showModuleIntro(moduleOrder[0]);
  }, [moduleOrder, showModuleIntro]);

  /**
   * Envia as respostas do módulo actual para pontuação.
   *
   * @returns true se a pontuação foi aceite; false se falhou (o step passa
   *   a "error") ou se não há sessão ou módulo.
   */
  const scoreCurrentModule = useCallback(async (): Promise<boolean> => {
    if (!sessionId || !currentModule) return false;
    setStep("scoring");
    try {
      const res = await fetchWithRetry(() =>
        authFetch("/api/progress-check/score-module/", {
          method: "POST",
          json: { session_id: sessionId, module: currentModule, answers },
        }),
      );
      if (!res.ok) {
        setStep("error");
        setErrorMessage(
          translate("progressCheckScoreFailed").replace(
            "{module}",
            translate(MODULE_LABEL_KEYS[currentModule] ?? currentModule),
          ),
        );
        return false;
      }
      return true;
    } catch {
      setStep("error");
      setErrorMessage(
        translate("progressCheckScoreNetworkError").replace("{module}", translate(MODULE_LABEL_KEYS[currentModule] ?? currentModule)),
      );
      return false;
    }
  }, [sessionId, currentModule, answers, authFetch]);

  /**
   * Conclui o Progress Check (POST /api/progress-check/complete/), guarda o
   * resultado para sobreviver a um refresh e, se aprovado, avisa o
   * dashboard de que a unidade foi concluída.
   */
  const completeProgressCheck = useCallback(async () => {
    if (!sessionId) return;
    try {
      const res = await fetchWithRetry(() =>
        authFetch("/api/progress-check/complete/", {
          method: "POST",
          json: { session_id: sessionId },
        }),
      );
      if (!res.ok) {
        setStep("error");
        setErrorMessage(translate("progressCheckCompleteFailed"));
        return;
      }
      const data = await res.json();
      const finalResult: ProgressCheckResult = {
        score: data.score,
        passed: data.passed,
        moduleScores: data.module_scores,
        threshold: data.threshold,
        feedbackAvailable: data.feedback_available ?? false,
      };
      setResult(finalResult);
      stopTimer();
      setProgressCheckTrulyStarted(false);
      setStep("completed");
      markProgressCheckResultPending(unitCode, finalResult);
      if (data.passed && unitId) {
        notifyUnitCompleted({ unitId });
      }
    } catch {
      setStep("error");
      setErrorMessage(translate("progressCheckCompleteNetworkError"));
    }
  }, [sessionId, stopTimer, unitId, unitCode, authFetch]);

  /**
   * true enquanto `advanceModule` está a correr. Impede pontuar o mesmo
   * módulo duas vezes (duplo clique, ou clique no instante em que o tempo
   * esgota e o avanço automático já começou).
   */
  const isAdvancingRef = useRef(false);

  const advanceModule = useCallback(async () => {
    if (isAdvancingRef.current) return;
    isAdvancingRef.current = true;
    try {
      stopTimer();
      const scored = await scoreCurrentModule();
      if (!scored) return;

      const nextIndex = moduleIndex + 1;
      if (nextIndex >= moduleOrder.length) {
        await completeProgressCheck();
        return;
      }
      setModuleIndex(nextIndex);
      await beginModule(moduleOrder[nextIndex], sessionId);
    } finally {
      isAdvancingRef.current = false;
    }
  }, [moduleIndex, moduleOrder, sessionId, beginModule, scoreCurrentModule, completeProgressCheck, stopTimer]);

  // Tempo esgotado: com o step em "exercises" e o temporizador em 0, avança
  // o módulo uma única vez e mostra o aviso. A marca é reposta quando o
  // step sai de "exercises".
  /** true depois do avanço automático do módulo actual. */
  const hasAutoAdvancedRef = useRef(false);
  useEffect(() => {
    if (step !== "exercises") {
      hasAutoAdvancedRef.current = false;
      return;
    }
    if (timerSeconds > 0 || hasAutoAdvancedRef.current) return;
    hasAutoAdvancedRef.current = true;
    setTimeExpired(true);
    void advanceModule();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [timerSeconds, step]);

  const dismissTimeExpired = useCallback(() => setTimeExpired(false), []);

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
        await beginModule(currentModule ?? moduleOrder[0], null);
        return "started";
      }

      // Módulos seguintes: os exercícios já foram carregados por
      // beginModule e o guard continua activo.
      setMessages([]);
      setStep("exercises");
      startTimer();
      return "started";
    },
    [sessionId, currentModule, moduleOrder, beginModule, fullscreenAvailable, requestFullscreen, startTimer, setMessages],
  );

  const saveAnswers = useAnswersPersistence({
    endpoint: "/api/progress-check/answers/",
    sessionId,
    answers,
    currentModule,
    currentExerciseIndex,
    isAnswering: step === "exercises",
    authFetch,
  });

  const showNextExercise = useCallback(() => {
    saveAnswers(currentExerciseIndex);
    setCurrentExerciseIndex((i) => {
      if (i + 1 >= exercises.length) {
        return i;
      }
      return i + 1;
    });
  }, [exercises.length, currentExerciseIndex, saveAnswers]);

  const showPreviousExercise = useCallback(() => {
    setCurrentExerciseIndex((i) => Math.max(0, i - 1));
  }, []);

  useProgressCheckResume({
    isProgressCheckMode,
    unitCode,
    step,
    start,
    setResult,
    setStep,
  });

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
    step,
    currentModule,
    sessionId,
    exercises,
    currentExerciseIndex,
    answers,
    onSelect,
    errorMessage,
    cooldownUntil,
    showNextExercise,
    showPreviousExercise,
    advanceModule,
    handleReadyOption,
    timeExpired,
    dismissTimeExpired,
    result,
    abandonReason,
    abandonOnExit: abandonOnManualExit,
  };
}
