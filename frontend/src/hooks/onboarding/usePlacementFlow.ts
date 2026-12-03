/**
 * src/hooks/onboarding/usePlacementFlow.ts
 *
 * Fluxo do teste de nivelamento no chat: botões "I'm ready" / "Give me a
 * moment", fullscreen e guard de integridade, temporizador único de 20 minutos
 * para o teste inteiro, envio das respostas, mensagens de erro e ordem
 * aleatória das opções.
 *
 * Segue a sequência do exame e do Progress Check, com estas diferenças: as
 * mensagens iniciais são fixas (useChatOpening), a sessão é anónima e só
 * existe em cache no servidor, cada resposta é enviada no momento e nada do
 * teste é gravado para sobreviver a um refresh — não há o equivalente ao
 * useAnswersPersistence do exame e do Progress Check.
 *
 * Um refresh fica na mesma rota e reabre a conversa da explicação, com os
 * botões de pronto: o `sessionId` está em memória e vai-se com ele, a sessão
 * do servidor fica órfã e expira, e as escolhas dos cinco passos continuam no
 * sessionStorage (`anglobot_onboarding`, escrito em Interests.tsx), que é o
 * que o PlacementGuard do App.tsx exige para deixar entrar.
 *
 * O estado e os pedidos do teste vêm de `usePlacement`, chamado pelo
 * componente e passado aqui nos parâmetros.
 */
import { useState, useEffect, useMemo, useCallback, useRef } from "react";
import type {
  MessageType,
  PlacementQuestion,
  PlacementStartResponse,
  PlacementAnswerResponse,
} from "../../types";
import { useAssessmentGuard } from "../chat/assessment/useAssessmentGuard";
import type { AbandonReason } from "../chat/assessment/useAssessmentGuard";
import { normalisePlacementAnswer, shuffleEntries } from "./placementHelpers";
import type { ReadyGateOutcome } from "../../components/chat/ReadyGate";

/**
 * Duração do teste inteiro, em segundos. O temporizador é único porque o
 * teste é adaptativo e o número de perguntas não é conhecido à partida.
 */
const PLACEMENT_TIMER_TOTAL_SECONDS = 20 * 60;

/* ─── TYPES ────────────────────────────────────────────────────────────────── */

/** Parâmetros de `usePlacementFlow`. */
export interface PlacementFlowParams {
  /** true na rota do placement. */
  isAssessmentMode: boolean;
  /** true enquanto o chat está a carregar; bloqueia respostas e opções. */
  isLoading: boolean;
  /** Liga e desliga o estado de carregamento do chat. */
  setIsLoading: (loading: boolean) => void;
  /** Escreve na lista de mensagens do chat. */
  setMessages: React.Dispatch<React.SetStateAction<MessageType[]>>;
  /** Chamado com o nível estimado quando o teste termina. */
  onEstimatedLevel?: (level: string) => void;
  /** Pergunta actual (`usePlacement`). */
  currentQuestion: PlacementQuestion | null;
  /** Nível estimado (`usePlacement`). */
  estimatedLevel: string | null;
  /** true quando o teste terminou (`usePlacement`). */
  placementCompleted: boolean;
  /** true com um pedido de placement em curso (`usePlacement`). */
  placementLoading: boolean;
  /** Sessão anónima do placement (`usePlacement`), enviada no abandono. */
  placementSessionId: string | null;
  /** Cria a sessão e carrega a primeira pergunta (`usePlacement`). */
  startPlacement: () => Promise<PlacementStartResponse>;
  /** Envia uma resposta (`usePlacement.submitAnswer`). */
  submitPlacementAnswer: (answer: string) => Promise<PlacementAnswerResponse>;
  /** Termina o teste com o nível estimado até ao momento (`usePlacement`). */
  forceComplete: () => void;
  /** Volta ao estado inicial do teste (`usePlacement`). */
  resetPlacement: () => void;
}

/** Estado e acções devolvidos por `usePlacementFlow`. */
export interface PlacementFlowReturn {
  /** true desde o clique em "I'm ready" com a sessão criada. */
  testStarted: boolean;
  /** Mostra os botões "I'm ready" / "Give me a moment". */
  showAssessmentOptions: boolean;
  /** Mostra ou esconde esses dois botões. */
  setShowAssessmentOptions: React.Dispatch<React.SetStateAction<boolean>>;
  /** Opções da pergunta actual, [letra, texto], em ordem aleatória. */
  shuffledPlacementOptions: [string, string][];
  /** Segundos que faltam no teste. */
  timerSeconds: number;
  /** Duração total do teste, em segundos. */
  timerTotal: number;
  /** Percentagem do tempo já decorrido (0–100). */
  timerProgress: number;
  /** true depois de o tempo esgotar; serve para mostrar o aviso. */
  timeExpired: boolean;
  /** Fecha o aviso de tempo esgotado. */
  dismissTimeExpired: () => void;
  /**
   * Resposta aos botões de arranque, para o `ReadyGate`. "ready" cria a
   * sessão e começa o teste; o desfecho devolvido diz à porta o que o bot
   * responde (a porta é que desenha a resposta, por baixo dos botões).
   */
  handleAssessmentOption: (
    optionCode: "ready" | "more_time",
  ) => Promise<ReadyGateOutcome>;
  /** Mostra a resposta no chat e envia-a ao backend. */
  submitAssessmentAnswer: (answer: string) => Promise<void>;
  /**
   * Chave de i18n do erro a mostrar no modal de aviso; null sem erro. É uma
   * só de cada vez: uma falha nova substitui a anterior, e uma resposta
   * aceite limpa-a.
   */
  errorKey: string | null;
  /** Fecha o modal de aviso. */
  dismissError: () => void;
  /**
   * Recomeça o teste do princípio, sem recarregar a página: repõe o relógio,
   * limpa o estado da tentativa e volta a mostrar os dois botões de
   * arranque. É a saída do fim sem respostas.
   */
  restartPlacement: () => void;
  /** Para o `useChatOpening`: muda a cada recomeço e repõe a explicação. */
  openingReplayToken: number;
  /** true depois de o guard detectar abandono. */
  isAbandoned: boolean;
  /** Motivo do abandono; null sem abandono. */
  abandonReason: AbandonReason | null;
}

/* ─── HOOK ─────────────────────────────────────────────────────────────────── */

/** Gere a interacção do teste de nivelamento no chat. */
export function usePlacementFlow({
  isAssessmentMode,
  isLoading,
  setIsLoading,
  setMessages,
  onEstimatedLevel,
  currentQuestion,
  estimatedLevel,
  placementCompleted,
  placementLoading,
  placementSessionId,
  startPlacement,
  submitPlacementAnswer,
  forceComplete,
  resetPlacement,
}: PlacementFlowParams): PlacementFlowReturn {
  const [testStarted, setTestStarted] = useState(false);
  const [showAssessmentOptions, setShowAssessmentOptions] = useState(false);

  /* ─── ERRO ─────────────────────────────────────────────────────────────── */
  // Os erros do teste não entram na conversa. Durante a prova o bloco do
  // exercício é o ecrã inteiro e a conversa está vazia: uma mensagem do bot
  // ficava lá até ao fim, a dizer que há um problema muito depois de ele
  // estar resolvido. Passam por um modal de aviso, um de cada vez, que se
  // fecha e não deixa rasto.
  const [errorKey, setErrorKey] = useState<string | null>(null);
  const dismissError = useCallback(() => setErrorKey(null), []);

  /**
   * Muda a cada recomeço do teste; é o que faz o useChatOpening escrever a
   * conversa da explicação outra vez.
   */
  const [openingReplayToken, setOpeningReplayToken] = useState(0);

  /* ─── CANCELAMENTO ──────────────────────────────────────────────────────── */
  // Declarados aqui, acima do `restartPlacement`, que os repõe: o recomeço
  // fecha o modal de cancelamento e volta a armar o guard.
  const [isAbandoned, setIsAbandoned] = useState(false);
  const [abandonReason, setAbandonReason] = useState<AbandonReason | null>(null);

  /* ─── TIMER ─────────────────────────────────────────────────────────────── */
  const [timerSeconds, setTimerSeconds] = useState(
    PLACEMENT_TIMER_TOTAL_SECONDS,
  );
  /** Identificador do `setInterval` activo, ou null quando parado. */
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const [timeExpired, setTimeExpired] = useState(false);
  const timerProgress = Math.round(
    ((PLACEMENT_TIMER_TOTAL_SECONDS - timerSeconds) /
      PLACEMENT_TIMER_TOTAL_SECONDS) *
      100,
  );

  const stopTimer = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  // Conta enquanto o teste está a decorrer; pára em 0 ou quando termina.
  useEffect(() => {
    if (!testStarted || placementCompleted) return;
    if (timerRef.current) return;
    timerRef.current = setInterval(() => {
      setTimerSeconds((s) => {
        if (s <= 1) {
          clearInterval(timerRef.current!);
          timerRef.current = null;
          return 0;
        }
        return s - 1;
      });
    }, 1000);
    return () => stopTimer();
  }, [testStarted, placementCompleted, stopTimer]);

  // Tempo esgotado: termina o teste uma única vez, com o nível estimado até
  // ao momento, e mostra o aviso.
  /** true depois da conclusão automática por tempo. */
  const hasAutoCompletedRef = useRef(false);
  useEffect(() => {
    if (!testStarted) {
      hasAutoCompletedRef.current = false;
      return;
    }
    if (timerSeconds > 0 || placementCompleted || hasAutoCompletedRef.current)
      return;
    hasAutoCompletedRef.current = true;
    setTimeExpired(true);
    stopTimer();
    forceComplete();
  }, [timerSeconds, testStarted, placementCompleted, stopTimer, forceComplete]);

  const dismissTimeExpired = useCallback(() => setTimeExpired(false), []);

  /** Repõe tudo para uma tentativa nova, sem sair da página. */
  const restartPlacement = useCallback(() => {
    stopTimer();
    hasAutoCompletedRef.current = false;
    setTimerSeconds(PLACEMENT_TIMER_TOTAL_SECONDS);
    setTimeExpired(false);
    setErrorKey(null);
    setIsAbandoned(false);
    setAbandonReason(null);
    setTestStarted(false);
    // Os botões saem já: a explicação vai ser escrita outra vez e eles só
    // voltam no fim dela. Sem isto ficavam no ecrã por cima da conversa nova.
    setShowAssessmentOptions(false);
    setMessages([]);
    resetPlacement();
    // A conversa da explicação é escrita de novo pelo useChatOpening, que por
    // omissão abre uma só vez por montagem. Os botões de pronto voltam no fim
    // dela, pela mão do onAssessmentReady, e não são postos aqui.
    setOpeningReplayToken((n) => n + 1);
  }, [stopTimer, resetPlacement, setMessages, setIsAbandoned, setAbandonReason]);

  /* ─── GUARD DE INTEGRIDADE ─────────────────────────────────────────────── */
  /**
   * Chamado pelo guard ao cancelar o teste: mudança de separador ou de
   * janela, saída do fullscreen, ou um segundo ecrã ligado a meio.
   */
  const handleAbandoned = useCallback(
    (reason: AbandonReason) => {
      setIsAbandoned(true);
      setAbandonReason(reason);
      stopTimer();
      setMessages([]);
    },
    [stopTimer, setMessages, setIsAbandoned, setAbandonReason],
  );

  // Activo desde "I'm ready" até ao fim do teste ou ao abandono.
  const { requestFullscreen, fullscreenAvailable, arm } = useAssessmentGuard({
    active: isAssessmentMode && testStarted && !placementCompleted && !isAbandoned,
    sessionId: placementSessionId,
    sessionType: "placement",
    onAbandoned: handleAbandoned,
  });


  /* ─── CONCLUSÃO ─────────────────────────────────────────────────────────── */
  // Comunica o nível estimado; o resultado é mostrado num modal pelo
  // ChatInterface.
  useEffect(() => {
    if (!isAssessmentMode || !placementCompleted || !estimatedLevel) return;
    onEstimatedLevel?.(estimatedLevel);
  }, [isAssessmentMode, placementCompleted, estimatedLevel, onEstimatedLevel]);

  /* ─── RESPOSTA ──────────────────────────────────────────────────────────── */
  const submitAssessmentAnswer = useCallback(
    async (answer: string): Promise<void> => {
      if (!currentQuestion || isLoading || placementLoading) return;

      // A resposta não entra na conversa: durante o teste o bloco do
      // exercício é o ambiente todo, como no exame (as mensagens foram limpas
      // ao começar). Só um erro aparece por cima do bloco.
      setIsLoading(true);

      try {
        const result = await submitPlacementAnswer(
          normalisePlacementAnswer(answer),
        );

        if (!result.completed && !result.next_question) {
          setErrorKey("placementNextQuestionFailed");
        } else {
          // A resposta passou: o aviso da tentativa anterior deixa de ser
          // verdade e sai.
          setErrorKey(null);
        }
      } catch {
        setErrorKey("placementAnswerFailed");
      } finally {
        setIsLoading(false);
      }
    },
    [
      currentQuestion,
      isLoading,
      placementLoading,
      setIsLoading,
      submitPlacementAnswer,
    ],
  );

  /* ─── BOTÕES DE ARRANQUE ────────────────────────────────────────────────── */
  // Recebe o código da opção e não o texto do botão, para a lógica não
  // depender da língua activa.
  const handleAssessmentOption = useCallback(
    async (optionCode: "ready" | "more_time"): Promise<ReadyGateOutcome> => {
      if (isLoading || placementLoading) return "retry";

      // "Give me a moment": nada muda no ecrã. A resposta do bot é desenhada
      // pelo `ReadyGate`, por baixo dos botões, que ficam onde estão.
      if (optionCode === "more_time") return "more_time";

      // Como no exame e no Progress Check, o teste só começa em fullscreen
      // (quando o browser o suporta).
      if (fullscreenAvailable) {
        const ok = await requestFullscreen();
        if (!ok) return "fullscreen_refused";
      }

      setTestStarted(true);
      arm();
      setIsLoading(true);
      // O teste ocupa o ecrã: as mensagens da conversa até aqui saem, para o
      // bloco das perguntas não aparecer no meio delas.
      setMessages([]);

      try {
        await startPlacement();
      } catch {
        // Sem sessão, o teste volta ao estado inicial: o temporizador não
        // conta e os botões voltam a aparecer para tentar de novo. O erro vai
        // no modal de aviso, não na conversa.
        setTestStarted(false);
        setErrorKey("placementStartFailed");
        return "retry";
      } finally {
        setIsLoading(false);
      }
      return "started";
    },
    [isLoading, placementLoading, setIsLoading, setMessages, startPlacement, fullscreenAvailable, requestFullscreen, arm],
  );

  /* ─── OPÇÕES ────────────────────────────────────────────────────────────── */
  const shuffledPlacementOptions = useMemo<[string, string][]>(() => {
    if (!currentQuestion || !currentQuestion.options) return [];
    return shuffleEntries(Object.entries(currentQuestion.options)) as [
      string,
      string,
    ][];
  }, [currentQuestion]);

  return {
    testStarted,
    showAssessmentOptions,
    setShowAssessmentOptions,
    shuffledPlacementOptions,
    timerSeconds,
    timerTotal: PLACEMENT_TIMER_TOTAL_SECONDS,
    timerProgress,
    timeExpired,
    dismissTimeExpired,
    handleAssessmentOption,
    submitAssessmentAnswer,
    errorKey,
    dismissError,
    restartPlacement,
    openingReplayToken,
    isAbandoned,
    abandonReason,
  };
}
