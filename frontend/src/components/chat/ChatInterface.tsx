/**
 * src/components/chat/ChatInterface.tsx
 *
 * Página do chat: junta os fluxos de lição (motor das lições), free talk,
 * placement, exame de nível, Progress Check e aula de exercícios do Practice
 * (hooks em hooks/chat e hooks/onboarding), o cabeçalho, as mensagens, os
 * botões de arranque, os exercícios das avaliações, a barra de steps da lição,
 * os avisos que não interrompem (NoticeRegion) e os modais.
 */
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import ChatHeader from "./ChatHeader";
import ChatMessage from "./ChatMessage";
import { ReadyGate, type ReadyGateOutcome } from "./ReadyGate";
import type { ReadyOption } from "./ReadyOptions";
import { ChatInputFooter } from "./ChatInputFooter";
import { LessonStepBar } from "./lesson/LessonStepBar";
import { scrollElementIntoContainer } from "../../lib/scrollInContainer";
import { ArrowDown, ArrowUp, Inbox, Loader2, RotateCcw } from "lucide-react";
import { useOnboarding } from "@/hooks/onboarding/useOnboarding";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { useChatUserProfile } from "../../hooks/chat/useChatUserProfile";
import { AlertModal } from "../common/AlertModal";
import { useOnboardingCompletion } from "../../hooks/onboarding/useOnboardingCompletion";
import type { CEFRLevel, LessonContext } from "../../types";

import { useChatSession } from "../../hooks/chat/useChatSession";
import { useChatMessages } from "../../hooks/chat/useChatMessages";
import { useChatOpening } from "../../hooks/chat/useChatOpening";
import { useLessonCompletion } from "../../hooks/chat/lesson/useLessonCompletion";
import { useExamFlow } from "../../hooks/chat/exam/useExamFlow";
import { useModuleTimer } from "../../hooks/chat/assessment/useModuleTimer";
import { useAudioPlays } from "../../hooks/chat/assessment/useAudioPlays";
import { exitFullscreenIfActive } from "../../hooks/chat/assessment/assessmentUtils";
import { InstallAppNotice } from "../dashboard/roadmap/AssessmentCardNotices";
import { usePWA, canStartExam } from "../../hooks/pwa/usePWA";
import { useFeatureFlags } from "../../hooks/system/useFeatureFlags";
import { stopAllAudio } from "../../lib/audioBus";
import { getModuleDuration } from "../../lib/examDurations";
import {
  getProgressCheckModuleDuration,
  PROGRESS_CHECK_MODULE_ORDER,
} from "../../lib/progressCheckDurations";
import { useProgressCheckFlow } from "../../hooks/chat/progress_check/useProgressCheckFlow";
import { ExamExercise } from "./assessment/exam/ExamExercise";
import { ExerciseWithProgress } from "./assessment/shared/ui/ExerciseWithProgress";
import { ExerciseNavigationBar } from "./assessment/shared/ui/ExerciseNavigationBar";
import { AssessmentErrorPanel } from "./assessment/shared/ui/AssessmentErrorPanel";
import { CalculatingResultsModal } from "./assessment/shared/modals/CalculatingResultsModal";
import { PlacementQuestionCard } from "./assessment/placement/PlacementQuestionCard";
import { PlacementResultModal } from "./assessment/placement/PlacementResultModal";
import { AssessmentAbandonedModal } from "./assessment/shared/modals/AssessmentAbandonedModal";
import { SubmitModuleModal } from "./assessment/shared/modals/SubmitModuleModal";
import { TimeExpiredModal } from "./assessment/shared/modals/TimeExpiredModal";
import { AudioPlayingWarningModal } from "./assessment/shared/modals/AudioPlayingWarningModal";
import {
  isExamAudioPlaying,
  registerAudioSwitchConfirmHandler,
} from "./assessment/shared/ui/examAudioSingleton";
import ExamResultsModal from "./assessment/exam/results/ExamResultsModal";
import ProgressCheckResultsModal from "./assessment/progress_check/results/ProgressCheckResultsModal";
import LessonStepCompleteModal from "./lesson/LessonStepCompleteModal";
import PracticeExerciseCompleteModal from "./practice/PracticeExerciseCompleteModal";
import { STEP_CONFIG } from "../dashboard/roadmap/roadmapUtils";
import { ProgressCheckExercise } from "./assessment/progress_check/ProgressCheckExercise";
import { usePlacement } from "../../hooks/onboarding/usePlacement";
import {
  usePlacementFlow,
} from "../../hooks/onboarding/usePlacementFlow";
import { chatExitPath, useExitModal } from "../../hooks/chat/useExitModal";
import { useCooldownDate } from "../../hooks/chat/assessment/useCooldownDate";
import { useFreeTalk } from "../../hooks/chat/free_talk/useFreeTalk";
import { useFreeTalkConversation } from "../../hooks/chat/free_talk/useFreeTalkConversation";
import FreeTalkActions from "./free_talk/FreeTalkActions";
import { FreeTalkLoadingModal } from "./free_talk/FreeTalkLoadingModal";
import { useWideLayout } from "../../hooks/chat/useWideLayout";
import { usePlacementResultModals } from "../../hooks/onboarding/usePlacementResultModals";
import { useChatSend } from "../../hooks/chat/useChatSend";
import {
  canExitFromHeader,
  chatHeaderTitle,
  practiceTitleParts,
  selectHeaderTimer,
  shouldShowHeaderProgress,
} from "./chatHeaderState";
import { RefreshWarningBanner } from "./RefreshWarningBanner";
import { ReviewModeNotice } from "./ReviewModeNotice";
import { TypingIndicator } from "./TypingIndicator";
import { ExitChatModal } from "./ExitChatModal";
import { NoticeRegion } from "./NoticeRegion";
import { usePracticeBankLesson } from "../../hooks/chat/practice_bank/usePracticeBankLesson";
import { useOutOfView } from "../../hooks/chat/practice_bank/useOutOfView";
import { PracticeLessonItem } from "./practice/PracticeLessonItem";
import { ScriptLessonView } from "./lesson/script/ScriptLessonView";
import { LanguageHintBox, ModerationNoticeBox } from "./lesson/script/ScriptNotices";
import { useScriptLesson } from "../../hooks/chat/lesson/useScriptLesson";
import { isAsideEvent, isScriptContext, type ScriptEvent } from "../../lib/lessonScript";
import { messageAsideItems, useAsideConversation, useAsideToggle } from "../../hooks/chat/lesson/useAsideConversation";
import { isPracticeAsking } from "../../lib/practiceLesson";
import { AsideConversation, AsideReopenButton } from "./lesson/script/AsideConversation";
import { LiveAnnouncer } from "../common/LiveAnnouncer";

/** Distância ao fim (px) abaixo da qual o chat ainda conta como "no fim". */
const CHAT_NEAR_BOTTOM_PX = 120;

/* ─── PROPS ────────────────────────────────────────────────────────────────── */

/** Props do `ChatInterface`. */
interface ChatInterfaceProps {
  /** true no placement do onboarding. */
  isAssessmentMode?: boolean;
  /** Modo pedido pela rota ("placement", "lesson", "progress_check", "level_exam", "free-talk", "practice-bank"). */
  purpose?: string;
  /** Step da lição; quando não é passado, vem do estado da navegação. */
  stepId?: string;
  /** Contexto da lição; quando não é passado, é pedido ao backend. */
  lessonContext?: LessonContext;
  /** true no exame de nível. */
  examMode?: boolean;
  /** Chamado ao confirmar a saída; sem ele, a saída navega para a página do modo. */
  onExit?: () => void;
}

/* ─── COMPONENT ────────────────────────────────────────────────────────────── */

/**
 * Ecrã de chat partilhado pelo placement, pelas lições (incluindo revisão e
 * prática), pelo free talk, pelo exame de nível, pelo Progress Check e pela
 * aula de exercícios do Practice. Liga os hooks de cada modo e escolhe o que
 * mostrar com base no modo activo.
 */
const ChatInterface: React.FC<ChatInterfaceProps> = ({
  isAssessmentMode = false,
  purpose = "free-talk",
  stepId,
  lessonContext: lessonContextProp,
  examMode = false,
  onExit,
}) => {
  const { t } = useTranslation();
  const navigate = useNavigate();

  // O contexto de onboarding só existe dentro do OnboardingProvider (rota do placement).
  let setEstimatedLevelCtx: ((level: CEFRLevel) => void) | undefined;
  let onboardingAvatarFile: File | null = null;
  try {
    const ctx = useOnboarding();
    setEstimatedLevelCtx = ctx.setEstimatedLevel;
    onboardingAvatarFile = ctx.data.avatar;
  } catch {
    setEstimatedLevelCtx = undefined;
  }

  /**
   * Acção à espera de confirmação porque há um áudio a tocar: navegar entre
   * exercícios ("navigation") ou trocar de leitor ("switch_player").
   */
  const [pendingAudioAction, setPendingAudioAction] = useState<{
    run: () => void;
    kind: "navigation" | "switch_player";
  } | null>(null);

  /* ─── SESSION ──────────────────────────────────────────────────────────── */
  const {
    unitId,
    activeStepId,
    isLessonMode,
    isExamMode,
    isProgressCheck,
    isReviewMode,
    isPracticeMode,
    isFreeTalk,
    discussionTopic,
    isPracticeBank,
    chatMode,
    headerMode,
    lessonName,
    unitOrder,
    lessonContext,
    contextLoading,
    contextFailed,
    variant,
    level,
    locationState,
  } = useChatSession({
    isAssessmentMode,
    examMode,
    stepId,
    lessonContext: lessonContextProp,
    purpose,
  });

  const isFreeTalkMode = isFreeTalk;
  // Lição: o servidor conduz o step (motor das lições) e a conversa vem de
  // useScriptLesson. Só depois de o contexto do step chegar se sabe que o step
  // existe (um step sem guião dá 404 e fica sem conversa).
  const isScriptLesson = isLessonMode && isScriptContext(lessonContext);

  // Browser móvel sem a app instalada: o nivelamento não arranca, a menos que
  // a flag o dispense. A mesma condição dos cards do exame e do Progress
  // Check (canStartExam), aplicada ao terceiro fluxo que usa o mesmo guard.
  const { environment: pwaEnvironment } = usePWA();
  const { mobile_placement_unlocked: mobilePlacementUnlocked } = useFeatureFlags();
  const placementBlockedOnMobile =
    isAssessmentMode && !mobilePlacementUnlocked && !canStartExam(pwaEnvironment);
  const isWide = useWideLayout();

  // No exame e no Progress Check, regista a função que o ExamAudioPlayer
  // chama antes de trocar de leitor com um áudio a tocar: abre o modal de
  // confirmação com o texto "switch_player". É removida ao desmontar ou ao
  // sair destes modos.
  useEffect(() => {
    if (!isExamMode && !isProgressCheck) return;
    registerAudioSwitchConfirmHandler((onConfirm) => {
      setPendingAudioAction({ run: onConfirm, kind: "switch_player" });
    });
    return () => registerAudioSwitchConfirmHandler(null);
  }, [isExamMode, isProgressCheck]);

  /* ─── USER PROFILE ───────────────────────────────────────────────────────── */
  // No Practice, a variante é a activa da conta (os cartões não a passam).
  const {
    userAvatar,
    nativeLanguage,
    botVoice,
    displayName,
    userNames,
    activeVariant,
    profileLoaded,
  } = useChatUserProfile(variant, { followActiveVariant: isPracticeBank });

  /* ─── PRACTICE — AULA DE EXERCÍCIOS ─────────────────────────────────────── */
  const practice = usePracticeBankLesson({
    enabled: isPracticeBank,
    profileLoaded,
    activeVariant,
  });

  /* ─── MESSAGES ─────────────────────────────────────────────────────────── */
  const {
    messages,
    setMessages,
    inputText,
    setInputText,
    isLoading,
    setIsLoading,
    callLLM,
    handleSend,
  } = useChatMessages();

  /* ─── PLACEMENT FLOW ────────────────────────────────────────────────────── */
  // Guarda o nível estimado no contexto de onboarding.
  const onEstimatedLevel = useCallback(
    (level: string) => {
      setEstimatedLevelCtx?.(level as CEFRLevel);
    },
    [setEstimatedLevelCtx],
  );

  const {
    currentQuestion,
    questionNumber: placementQuestionNumber,
    completed: placementCompleted,
    estimatedLevel,
    loading: placementLoading,
    sessionId: placementSessionId,
    endedWithoutResult: placementEndedWithoutResult,
    endedWithoutAnswers: placementEndedWithoutAnswers,
    startPlacement,
    submitAnswer: submitPlacementAnswer,
    resetPlacement,
    forceComplete,
  } = usePlacement();

  const {
    testStarted,
    showAssessmentOptions,
    setShowAssessmentOptions,
    shuffledPlacementOptions,
    timerSeconds: placementTimerSeconds,
    timerTotal: placementTimerTotal,
    timerProgress: placementTimerProgress,
    timeExpired: placementTimeExpired,
    dismissTimeExpired: dismissPlacementTimeExpired,
    errorKey: placementErrorKey,
    dismissError: dismissPlacementError,
    restartPlacement,
    openingReplayToken: placementOpeningReplayToken,
    handleAssessmentOption,
    submitAssessmentAnswer,
    isAbandoned: placementIsAbandoned,
    abandonReason: placementAbandonReason,
  } = usePlacementFlow({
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
  });

  const { showCalculatingModal, showResultModal } = usePlacementResultModals({
    isAssessmentMode,
    placementCompleted,
    estimatedLevel,
  });

  /* ─── PERSIST + NAVIGATE ─────────────────────────────────────────────────── */
  const { persistingResult, persistFailed, persistUsernameTaken, handleStartLearning } = useOnboardingCompletion(
    estimatedLevel,
    onboardingAvatarFile,
  );

  /* ─── ABERTURA (placement e free talk) ─────────────────────────────────── */
  // Mostra as opções do placement quando terminam as mensagens iniciais.
  const onAssessmentReady = useCallback(
    () => setShowAssessmentOptions(true),
    [setShowAssessmentOptions],
  );

  useChatOpening({
    isAssessmentMode,
    isFreeTalkMode,
    lessonContext,
    chatMode,
    variant,
    setMessages,
    setIsLoading,
    callLLM,
    onAssessmentReady,
    replayToken: placementOpeningReplayToken,
  });

  /* ─── LIÇÃO ────────────────────────────────────────────────────────────── */
  const {
    lessonCompleted,
    unitSteps,
    completedSteps,
    showLessonCompleteModal,
    lessonCompleteReport,
    lessonCompleteNextStepId,
    lessonCompleteNextUnderConstruction,
    handleLessonComplete,
  } = useLessonCompletion({ activeStepId, unitId, variant });

  const script = useScriptLesson({
    enabled: isScriptLesson,
    unitId,
    stepId: activeStepId,
    variant,
  });
  // Conversa ao lado da tarefa: as perguntas livres abrem-na, Continuar fecha-a.
  const aside = useAsideConversation(script.events, script.state);
  const scriptMainEvents = useMemo(() => script.events.filter((event) => !isAsideEvent(event)), [script.events]);

  // Na aula do Practice, a mesma regra: as perguntas a meio do exercício abrem a
  // conversa ao lado; o exercício seguinte fecha-a.
  const practiceCurrent = practice.items.length > 0 ? practice.items[practice.items.length - 1] : null;
  const practiceAsideMessages = useMemo(
    () => (practiceCurrent ? practiceCurrent.messages.filter((m) => m.aside) : []),
    [practiceCurrent],
  );
  const practiceAside = useAsideToggle(practiceAsideMessages.length, practiceCurrent?.key ?? null);
  const practiceAsking = practiceCurrent ? isPracticeAsking(practiceCurrent) : false;

  // A conversa ao lado que está em uso (lição com guião ou aula do Practice).
  const asidePanel = isScriptLesson
    ? {
        items: aside.events,
        pending: aside.pending,
        typing: false,
        open: aside.open,
        setOpen: aside.setOpen,
        count: aside.questionCount,
      }
    : isPracticeBank
      ? {
          items: messageAsideItems(practiceAsideMessages),
          pending: null,
          typing: practiceAsking,
          open: practiceAside.open,
          setOpen: practiceAside.setOpen,
          count: practiceAsideMessages.filter((m) => m.sender === "user").length,
        }
      : null;

  const finishScriptStep = (event: Extract<ScriptEvent, { kind: "summary" }>) => {
    // O modal leva só o relatório; a despedida do bot (em inglês) já ficou no
    // chat. A conversa fica gravada no servidor (LessonStepSession).
    void handleLessonComplete(event.report);
  };

  /* ─── EXAM FLOW ─────────────────────────────────────────────────────────── */
  // Temporizador e reproduções de áudio do exame: os valores são mostrados
  // aqui e o useExamFlow controla-os.
  const examTimer = useModuleTimer(getModuleDuration("listening", level ?? "C2") * 60);
  const {
    audioPlaysUsed,
    recordAudioPlay,
    resetAudioPlays: resetExamAudioPlays,
  } = useAudioPlays();

  const {
    examStep,
    examLessonContext,
    examExercises,
    currentExerciseIndex,
    uniqueExerciseParts,
    showNextExercise,
    showPreviousExercise,
    examAnswers,
    setExamAnswer,
    currentModule,
    handleReadyOption,
    handleSubmit,
    showSubmitModal,
    setShowSubmitModal,
    timeExpired: examTimeExpired,
    dismissTimeExpired: dismissExamTimeExpired,
    isAbandoned,
    abandonReason,
    abandonOnExit: examAbandonOnExit,
    examResult,
    showCalculatingResults,
    sessionId,
  } = useExamFlow({
    isExamMode,
    level: level ?? "C2",
    variant,
    module: "listening",
    setMessages,
    setIsLoading,
    callLLM,
    chatMode,
    unitId,
    firstName: displayName?.trim().split(/\s+/)[0] || "",
    timer: examTimer,
    resetAudioPlays: resetExamAudioPlays,
  });

  /* ─── PROGRESS CHECK FLOW ───────────────────────────────────────────────── */
  // Temporizador e reproduções de áudio do Progress Check: os valores são
  // mostrados aqui e o useProgressCheckFlow controla-os. A rota
  // /progress-check/:unitId usa o código da unidade, por isso unitCode é
  // unitId.
  // O nível sai do código da unidade (`A1_U1`) quando a rota não o traz: sem
  // ele a procura cai no valor de recurso de 15 minutos e o total do
  // cronómetro fica errado (ver `durationLevel`, useProgressCheckFlow).
  const pcTimer = useModuleTimer(
    getProgressCheckModuleDuration(
      PROGRESS_CHECK_MODULE_ORDER[0],
      level ?? unitId?.split("_")[0] ?? "",
    ) * 60,
  );
  const {
    audioPlaysUsed: pcAudioPlaysUsed,
    recordAudioPlay: pcRecordAudioPlay,
    resetAudioPlays: resetPcAudioPlays,
  } = useAudioPlays();

  const {
    step: pcStep,
    sessionId: pcSessionId,
    exercises: pcExercises,
    currentExerciseIndex: pcCurrentExerciseIndex,
    answers: pcAnswers,
    onSelect: pcOnSelect,
    errorMessage: pcErrorMessage,
    cooldownUntil: pcCooldownUntil,
    currentModule: pcCurrentModule,
    handleReadyOption: pcHandleReadyOption,
    showNextExercise: pcShowNextExercise,
    showPreviousExercise: pcShowPreviousExercise,
    advanceModule: pcAdvanceModule,
    result: pcResult,
    abandonReason: pcAbandonReason,
    abandonOnExit: pcAbandonOnExit,
    timeExpired: pcTimeExpired,
    dismissTimeExpired: dismissPcTimeExpired,
  } = useProgressCheckFlow({
    isProgressCheckMode: isProgressCheck,
    unitCode: unitId ?? "",
    variant,
    level: level ?? "",
    unitLabel: lessonName,
    unitOrder,
    setMessages,
    setIsLoading,
    callLLM,
    chatMode,
    unitId,
    firstName: displayName?.trim().split(/\s+/)[0] || "",
    timer: pcTimer,
    resetAudioPlays: resetPcAudioPlays,
  });

  const pcCurrentExercise = pcExercises[pcCurrentExerciseIndex] ?? null;
  const isLastPcExercise = pcCurrentExerciseIndex === pcExercises.length - 1;

  /* ─── FREE TALK ─────────────────────────────────────────────────────────── */
  const {
    suggestions,
    suggestionsLoading,
    topics,
    topicsLoading,
    showSuggestions,
    showTopics,
    conversationBlocked,
    blockedUntil,
    fetchSuggestions,
    toggleTopics,
    closePanels,
    checkBlocked,
    clearSuggestions,
  } = useFreeTalk(discussionTopic);

  /* ─── EXIT MODAL ────────────────────────────────────────────────────────── */
  // Para onde leva sair daqui: na aula de exercícios, o cartão do skill; nos
  // restantes, o que o pai mandar.
  const leaveChat = isPracticeBank ? practice.backToCard : onExit;

  // Saída imediata, sem o modal de confirmação. A rota da lição não passa
  // `onExit` — quem sai de uma lição passa pelo modal, que navega sozinho —,
  // por isso uma cópia gravada tem de ter aqui o mesmo destino, senão o
  // cabeçalho fica sem botão de fechar.
  const leaveChatNow = useCallback(() => {
    if (leaveChat) {
      leaveChat();
      return;
    }
    navigate(chatExitPath(headerMode), { replace: true });
  }, [leaveChat, navigate, headerMode]);

  /** true quando já existe sessão no servidor, e portanto tentativa gasta. */
  const assessmentStarted = isExamMode
    ? sessionId !== null
    : isProgressCheck
      ? pcSessionId !== null
      : false;

  // Data da próxima tentativa, para o aviso de saída e para o de
  // cancelamento. O pedido só parte com sessão criada: antes disso sair não
  // gasta tentativa e não há período de espera para nomear.
  const cooldownPath =
    !assessmentStarted
      ? null
      : isExamMode && level
        ? `/api/exam/availability/?level=${level}`
        : isProgressCheck && unitId
          ? `/api/progress-check/availability/?unit_code=${encodeURIComponent(unitId)}&variant=${variant}`
          : null;
  const exitCooldownUntil = useCooldownDate(cooldownPath);

  // Sair pelo X a meio de um exame ou de um Progress Check cancela a sessão: o
  // servidor fica a saber, com o motivo `manual_exit`, e o aviso de
  // cancelamento toma conta do ecrã — daí o true, que diz ao modal de saída
  // para não navegar. Fora destes dois modos não há sessão de avaliação, e a
  // saída segue o seu caminho normal.
  //
  // Quem decide é o próprio fluxo: devolve true quando havia sessão para
  // cancelar, e false quando ainda não havia nada criado — nesse caso a saída
  // segue o caminho normal, sem aviso de cancelamento e sem tentativa gasta.
  const abandonOnManualExit = useCallback(async () => {
    if (isExamMode) return await examAbandonOnExit();
    if (isProgressCheck) return await pcAbandonOnExit();
    return false;
  }, [isExamMode, isProgressCheck, examAbandonOnExit, pcAbandonOnExit]);

  const {
    showExitModal,
    exitLoading,
    modalCopy,
    setShowExitModal,
    handleConfirmExit,
  } = useExitModal({
    headerMode,
    // Na aula de exercícios, confirmar a saída volta ao cartão do skill.
    onExit: leaveChat,
    onBeforeExit: abandonOnManualExit,
    assessmentStarted,
    cooldownUntil: exitCooldownUntil,
    // O bloqueio é da conta e fecha qualquer conversa, não só o free talk: o
    // modal de saída passa a ser o do bloqueio em todos os modos.
    conversationBlocked,
    blockedUntil,
    practiceBank: isPracticeBank,
  });

  const {
    handleSuggestionSelect,
    handleTopicSelect,
    handleSuggestionsClick,
  } = useFreeTalkConversation({
    isFreeTalkMode,
    messages,
    setInputText,
    showSuggestions,
    fetchSuggestions,
    closePanels,
    checkBlocked,
    clearSuggestions,
  });

  /* ─── SCROLL ────────────────────────────────────────────────────────────── */
  const scrollRef = useRef<HTMLDivElement>(null);
  // O aluno está perto do fim da conversa? Actualizado a cada scroll. Se subiu
  // (para voltar a ouvir um áudio, ver a imagem ou reler), o conteúdo novo não o
  // puxa para baixo: aparece o botão "Novas mensagens".
  const nearBottomRef = useRef(true);
  const [hasNewBelow, setHasNewBelow] = useState(false);

  const handleChatScroll = useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    const near = el.scrollHeight - el.scrollTop - el.clientHeight < CHAT_NEAR_BOTTOM_PX;
    nearBottomRef.current = near;
    if (near) setHasNewBelow(false);
  }, []);

  const scrollChatToBottom = useCallback(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: "smooth",
    });
    nearBottomRef.current = true;
    setHasNewBelow(false);
  }, []);

  useEffect(() => {
    // A mensagem que o próprio aluno acabou de enviar leva sempre ao fim.
    const lastIsUser = messages[messages.length - 1]?.sender === "user";
    if (nearBottomRef.current || lastIsUser) {
      scrollChatToBottom();
    } else {
      setHasNewBelow(true);
    }
  }, [
    scrollChatToBottom,
    messages,
    isLoading,
    showAssessmentOptions,
    currentQuestion,
    placementCompleted,
    showSuggestions,
    showTopics,
  ]);

  /* ─── PRACTICE — SCROLL E CHIP ──────────────────────────────────────────── */
  // Início de cada bloco da aula, para o scroll até ao exercício novo.
  const practiceItemRefs = useRef<Record<string, HTMLDivElement | null>>({});
  // Cartão do exercício actual (o único alvo do chip "Voltar ao exercício").
  const [practiceCard, setPracticeCard] = useState<HTMLElement | null>(null);
  const practiceCardSide = useOutOfView(scrollRef, isPracticeBank ? practiceCard : null);

  // O que já foi visto da aula, para distinguir um exercício novo de uma fala
  // nova: um exercício novo leva o scroll para o início do bloco dele; uma
  // fala nova do exercício actual segue a regra do resto do chat (vai ao fim
  // se o aluno está no fim ou se foi ele que escreveu; senão, aparece o botão
  // "Novas mensagens").
  // A chave do exercício, e não o tamanho da lista: a aula mostra um exercício
  // de cada vez, por isso a lista tem sempre um item e uma condição sobre o
  // comprimento dela (`items.length > seen.items`) nunca é verdadeira.
  // As falas do bot para o LiveAnnouncer (sem os avisos nem as pistas, que
  // têm região própria).
  const botAnnouncements = useMemo(
    () => messages.filter((m) => m.sender === "ai" && !m.notice && !m.hint).map((m) => ({ id: m.id, text: m.text })),
    [messages],
  );

  const practiceSeenRef = useRef({ key: "", messages: 0, pending: 0 });
  useEffect(() => {
    if (!isPracticeBank) return;
    const items = practice.items;
    const current = items[items.length - 1];
    // As perguntas a meio do exercício vão para a conversa ao lado: não mexem
    // no scroll do percurso (a tarefa fica no sítio).
    const asking = current ? isPracticeAsking(current) : false;
    const messages = current?.messages.filter((m) => !m.aside).length ?? 0;
    const pending = asking ? 0 : (current?.pending ?? 0);
    const seen = practiceSeenRef.current;
    practiceSeenRef.current = { key: current?.key ?? "", messages, pending };
    if (!current) return;
    if (current.key !== seen.key) {
      // O primeiro exercício da aula já começa no topo: só se rola a partir do
      // segundo (sem chave anterior, é o primeiro).
      if (seen.key) {
        scrollElementIntoContainer(practiceItemRefs.current[current.key], { block: "start", behavior: "smooth" });
      }
      return;
    }
    // Só conta o que cresceu: uma mensagem nova ou o indicador de escrita a
    // aparecer. Uma mensagem retirada (pedido falhado) não mexe no scroll.
    if (messages <= seen.messages && pending <= seen.pending) return;
    const last = current.messages[current.messages.length - 1];
    if (nearBottomRef.current || last?.sender === "user") {
      scrollChatToBottom();
    } else {
      setHasNewBelow(true);
    }
  }, [isPracticeBank, practice.items, scrollChatToBottom]);

  const scrollToPracticeExercise = () => {
    scrollElementIntoContainer(practiceCard, { block: "start", behavior: "smooth" });
  };

  /** Envia a mensagem da caixa para o exercício actual; se não for entregue, volta à caixa. */
  const onScriptSend = () => {
    const text = inputText;
    if (!text.trim() || script.busy) return;
    setInputText("");
    // Fora de um momento aberto é uma pergunta: aparece logo na conversa ao lado.
    const isQuestion = script.state?.waiting !== "open";
    if (isQuestion) aside.ask(text.trim());
    void script.sendText(text.trim()).then((delivered) => {
      if (delivered) return;
      // Não foi entregue: a pergunta volta à caixa.
      aside.cancel();
      setInputText(text);
    });
  };

  const onPracticeSend = () => {
    const text = inputText;
    if (!text.trim() || !practice.canSend) return;
    setInputText("");
    void practice.sendMessage(text).then((delivered) => {
      // A caixa esteve desactivada durante o pedido, por isso está vazia.
      if (!delivered) setInputText(text);
    });
  };

  /* ─── SEND HANDLER ──────────────────────────────────────────────────────── */
  const { onSend } = useChatSend({
    isAssessmentMode,
    testStarted,
    hasPlacementQuestion: Boolean(currentQuestion),
    placementCompleted,
    submitAssessmentAnswer,
    isFreeTalkMode,
    conversationBlocked,
    closePanels,
    chatMode,
    lessonContext,
    variant,
    inputText,
    setInputText,
    handleSend,
  });

  /* ─── EXAME — EXERCÍCIO ACTUAL ──────────────────────────────────────────────
     Usado pela área de exercícios e pela barra de navegação. */
  const currentExamPartNum = uniqueExerciseParts[currentExerciseIndex];
  const currentExamExercise = examExercises.find(
    (e) => e.exercise_number === currentExamPartNum,
  );
  const isLastExamExercise =
    currentExerciseIndex === uniqueExerciseParts.length - 1;

  // Progresso do step actual (0–100), mostrado no segmento do step na barra dos steps.
  const stepDone = script.state?.progress.done ?? 0;
  const stepTotal = script.state?.progress.total ?? 0;
  const stepProgress = lessonCompleted ? 100 : stepTotal > 0 ? (stepDone / stepTotal) * 100 : 0;

  const headerShowProgress = shouldShowHeaderProgress({
    isExamMode,
    examStep,
    isAssessmentMode,
    testStarted,
    isLessonMode,
    headerMode,
    lessonStarted: isScriptLesson,
  });

  const headerTimer = selectHeaderTimer({
    isExamMode,
    examStep,
    examTimer,
    isProgressCheck,
    pcStep,
    pcTimer,
    isAssessmentMode,
    testStarted,
    placementTimer: {
      timerSeconds: placementTimerSeconds,
      timerTotal: placementTimerTotal,
      timerProgress: placementTimerProgress,
    },
  });

  /* ─── PRACTICE: ABERTURA ────────────────────────────────────────────────── */
  // A aula de exercícios abre com o bot a cumprimentar e a dizer o que vem a
  // seguir; o exercício só é pedido depois do "I'm ready", para a página não
  // abrir com um exercício no ecrã sem uma palavra antes.
  const practiceIntroSeeded = useRef(false);
  useEffect(() => {
    if (!isPracticeBank || !practice.skill || practiceIntroSeeded.current) return;
    if (!practice.introMessages.length) return;
    practiceIntroSeeded.current = true;
    setMessages(
      practice.introMessages.map((text, index) => ({
        id: Date.now() + index,
        text,
        sender: "ai" as const,
      })),
    );
  }, [isPracticeBank, practice.skill, practice.introMessages, setMessages]);

  // A porta de arranque da lição com guião vive dentro da `ScriptLessonView`,
  // que avisa por `onGateChange`: a caixa de texto fica desligada enquanto ela
  // estiver à vista.
  const [scriptGateOpen, setScriptGateOpen] = useState(false);

  const handlePracticeReadyOption = (option: ReadyOption): ReadyGateOutcome => {
    // "Give me a moment": nada muda no ecrã. A resposta do bot é desenhada
    // pelo `ReadyGate`, por baixo dos botões, que ficam onde estão.
    if (option !== "ready") return "more_time";
    // A aula começa: as falas de apresentação saem do ecrã e fica só o
    // exercício e a conversa dele, como no placement, no exame e no Progress
    // Check. Nada disto se perde — a apresentação é do momento do arranque.
    setMessages([]);
    practice.start();
    return "started";
  };

  /**
   * Saída do ecrã de erro do exame ou do Progress Check: sai do fullscreen,
   * se estiver activo, e volta ao dashboard.
   */
  const leaveAssessmentToDashboard = async () => {
    await exitFullscreenIfActive();
    navigate("/dashboard/lessons", { replace: true });
  };

  /**
   * Botão do resultado do placement: sai do fullscreen, se estiver activo, e
   * guarda o nível e segue para o resto do onboarding.
   */
  const startLearningAfterPlacement = async () => {
    await exitFullscreenIfActive();
    await handleStartLearning();
  };

  /**
   * Executa uma acção de navegação do exame ou do Progress Check. Com um
   * áudio a tocar, guarda-a em `pendingAudioAction` para o modal de
   * confirmação a executar.
   */
  const runAfterAudioCheck = (run: () => void) => {
    if (isExamAudioPlaying()) {
      setPendingAudioAction({ run, kind: "navigation" });
    } else {
      run();
    }
  };

  /* ─── SILÊNCIO AO MUDAR DE STEP OU DE EXERCÍCIO ─────────────────────────── */
  // Mudar de step da lição ou de exercício do exame ou do Progress Check pára
  // o áudio anterior (lib/audioBus.ts). Sem isto, o áudio de um exercício
  // continuava a tocar por cima do seguinte.
  useEffect(() => {
    stopAllAudio();
  }, [activeStepId, currentExerciseIndex, pcCurrentExerciseIndex]);

  // Sair do chat (para o dashboard, para o roadmap ou para outra lição) cala
  // tudo o que esteja a tocar.
  useEffect(() => stopAllAudio, []);

  /**
   * O título do cabeçalho. Numa conversa aberta a partir do Practice, o que
   * está a ser praticado vai destacado dentro dele; nos outros modos é o
   * texto inteiro.
   */
  const renderChatHeaderTitle = (): React.ReactNode => {
    const titleParams = {
      headerMode,
      locationLessonName: locationState?.lessonName,
      level,
      isFreeTalk,
      isPracticeMode,
      t,
    };
    const parts = practiceTitleParts(titleParams);
    if (!parts) return chatHeaderTitle(titleParams);
    return (
      <>
        {parts.prefix}
        <span lang="en" className="italic text-indigo-300">
          {parts.practised}
        </span>
        {parts.suffix}
      </>
    );
  };

  /* ─── RENDER ────────────────────────────────────────────────────────────── */
  return (
    <div className="flex flex-col h-screen w-full overflow-hidden">
      <NoticeRegion />
      {/* O cabeçalho e o corpo partilham o mesmo contentor com padding, para as margens coincidirem. */}
      <div className="flex flex-col flex-1 overflow-hidden p-3 gap-3">
        <ChatHeader
          title={
            isPracticeBank
              ? t(practice.titleKey)
              : renderChatHeaderTitle()
          }
          mode={headerMode}
          stepId={activeStepId ?? undefined}
          lessonCompleted={lessonCompleted}
          questionCount={stepDone}
          totalQuestions={stepTotal}
          showProgress={headerShowProgress}
          onExit={
            canExitFromHeader(
              headerMode,
              Boolean(examResult) || (pcStep === "completed" && Boolean(pcResult)),
            )
              ? isReviewMode
                // Cópia gravada: não há progresso por perder nem passo que
                // recomece, e o modal de confirmação não se aplica.
                ? leaveChatNow
                : () => setShowExitModal(true)
              : undefined
          }
          examTimerSeconds={headerTimer.seconds}
          examTimerTotal={headerTimer.total}
          examTimerProgress={headerTimer.progress}
        >
          {isLessonMode && activeStepId && (
            <LessonStepBar
              steps={unitSteps}
              completedStepIds={completedSteps}
              activeStepId={activeStepId}
              compact={!isWide}
              currentProgress={stepProgress}
            />
          )}
        </ChatHeader>

        {isReviewMode && <ReviewModeNotice />}

        <main id="conteudo" className="flex flex-col flex-1 overflow-hidden gap-3">
          {/* Num step por concluir, um refresh recomeça o step do início
              (acção "begin"): o aviso aplica-se até o step acabar. */}
          {((headerMode === "lesson" && !(script.state?.done || isReviewMode || lessonCompleted)) ||
            headerMode === "progress_check") && (
            <RefreshWarningBanner />
          )}

          <div className="flex flex-1 overflow-hidden gap-3">
            {/* Chat. */}
            <div
              className={`flex flex-col flex-1 overflow-hidden min-w-90 border border-white/15 rounded-2xl bg-[rgba(10,14,26,0.55)] backdrop-blur-xl`}
            >
              <div
                ref={scrollRef}
                onScroll={handleChatScroll}
                className="flex-1 overflow-y-auto px-3 sm:px-6 py-4 space-y-4 custom-scrollbar"
              >
                {contextLoading && (
                  <div className="flex items-center gap-2 text-white/80 text-xs py-2">
                    <Loader2 size={14} className="animate-spin" />
                    {t("loadingLessonContent")}
                  </div>
                )}

                {/* O step não carregou (sem guião ou sem rede): diz e leva de volta. */}
                {isLessonMode && contextFailed && !contextLoading && (
                  <div role="alert" className="space-y-3 rounded-2xl border border-rose-200/40 bg-rose-500/10 p-4 text-white">
                    <p>{t("lessonNotLoaded")}</p>
                    <button
                      type="button"
                      onClick={() => navigate("/dashboard/lessons", { replace: true })}
                      className="min-h-11 rounded-xl bg-indigo-700 px-5 text-xs font-black uppercase tracking-widest text-white hover:bg-indigo-800"
                    >
                      {t("backToRoadmap")}
                    </button>
                  </div>
                )}

                {isScriptLesson && unitId && activeStepId && (
                  <ScriptLessonView
                    events={scriptMainEvents}
                    state={script.state}
                    busy={script.busy}
                    typing={script.busy && !aside.pending}
                    failed={script.failed}
                    onRetry={script.retry}
                    unitId={unitId}
                    level={lessonContext?.cefr ? String(lessonContext.cefr) : (level ?? "")}
                    variant={variant as "UK" | "US"}
                    stepId={activeStepId}
                    readOnly={isReviewMode || lessonCompleted}
                    onContinue={(blockId) => void script.continueBlock(blockId)}
                    onGrade={script.grade}
                    onSpokenTurn={script.spokenTurn}
                    onSpokenFinish={script.spokenFinish}
                    onWritingFeedback={script.writingFeedback}
                    onUseSentence={setInputText}
                    actionFailed={script.actionFailed}
                    onDismissActionFailed={script.dismissActionFailed}
                    onFinish={finishScriptStep}
                    nativeLanguage={nativeLanguage}
                    userAvatar={userAvatar}
                    userNames={userNames}
                    botVoice={botVoice}
                    onGateChange={setScriptGateOpen}
                  />
                )}

                {/* As falas novas do bot anunciadas uma vez. */}
                {!isScriptLesson && <LiveAnnouncer items={botAnnouncements} />}
                {!isScriptLesson && messages.map((msg, idx) => {
                  const isLastMessage = idx === messages.length - 1;
                  const isLastAiMessage = isLastMessage && msg.sender === "ai";
                  return (
                    <React.Fragment key={msg.id}>
                      {msg.notice ? (
                        <ModerationNoticeBox notice={msg.notice} />
                      ) : msg.hint ? (
                        <LanguageHintBox
                          english={msg.hint.english}
                          onUse={isFreeTalkMode && conversationBlocked ? undefined : setInputText}
                        />
                      ) : (
                      <ChatMessage
                        text={msg.text}
                        sender={msg.sender}
                        disableTranslation={testStarted && isAssessmentMode}
                        nativeLanguage={nativeLanguage}
                        userAvatar={userAvatar}
                        userNames={userNames}
                        botVoice={botVoice}
                      />
                      )}
                      {isFreeTalkMode && isLastAiMessage && !isLoading && (
                        <FreeTalkActions
                          suggestions={suggestions}
                          suggestionsLoading={suggestionsLoading}
                          topics={topics}
                          topicsLoading={topicsLoading}
                          showSuggestions={showSuggestions}
                          showTopics={showTopics}
                          conversationBlocked={conversationBlocked}
                          onSuggestionsClick={handleSuggestionsClick}
                          onTopicsClick={toggleTopics}
                          onSuggestionSelect={handleSuggestionSelect}
                          onTopicSelect={handleTopicSelect}
                        />
                      )}
                    </React.Fragment>
                  );
                })}

                {/* Aula de exercícios do Practice: um bloco por exercício, com a
                    abertura do bot, o exercício e a conversa sobre ele. */}
                {isPracticeBank &&
                  practice.items.map((item) => (
                    <PracticeLessonItem
                      key={item.key}
                      item={item}
                      variant={practice.variant}
                      nativeLanguage={nativeLanguage}
                      userAvatar={userAvatar}
                      userNames={userNames}
                      botVoice={botVoice}
                      onFinished={practice.finishExercise}
                      onUseSentence={setInputText}
                      hideTyping={item.key === practiceCurrent?.key && practiceAsking}
                      itemRef={(node) => {
                        practiceItemRefs.current[item.key] = node;
                      }}
                      exerciseRef={item.key === practice.currentKey ? setPracticeCard : undefined}
                    />
                  ))}

                {isPracticeBank && practice.loading && <TypingIndicator />}

                {/* O pedido que fecha e grava o exercício não chegou ao
                    servidor: sem ele nada ficou guardado. O aviso diz isso e
                    dá as duas saídas — repetir o pedido, ou voltar à página do
                    skill sem a aula contar. */}
                {isPracticeBank && practice.closeFailed && !practice.completed && (
                  <div role="alert" className="space-y-3 rounded-2xl border border-rose-200/40 bg-rose-500/10 p-4 text-white">
                    <p>{t("practiceFinishFailed")}</p>
                    <div className="flex flex-wrap gap-2">
                      <button type="button" onClick={practice.retryFinish} className="min-h-11 practice-cta-btn">
                        <RotateCcw size={16} aria-hidden="true" />
                        {t("retry")}
                      </button>
                      <button type="button" onClick={practice.backToCard} className="min-h-11 practice-cta-btn">
                        {t("practiceBack")}
                      </button>
                    </div>
                  </div>
                )}

                {/* Fim da aula: o exercício está corrigido e o bot já o
                    fechou. O modal de conclusão não salta sozinho — o aluno lê
                    a correcção e a fala de fecho e acaba quando quiser, como
                    no resumo de um step de lição. */}
                {isPracticeBank && practice.finished && !practice.completed && (
                  <section
                    aria-labelledby="practice-lesson-finish"
                    className="flex justify-end rounded-2xl border border-emerald-200/30 bg-emerald-500/10 p-4 sm:p-6"
                  >
                    <h3 id="practice-lesson-finish" className="sr-only">
                      {t("practiceFinishTitle")}
                    </h3>
                    <button
                      type="button"
                      onClick={practice.endExercise}
                      className="min-h-11 rounded-xl bg-indigo-700 px-5 text-sm font-black uppercase tracking-wider text-white hover:bg-indigo-800"
                    >
                      {t("practiceFinishExercise")}
                    </button>
                  </section>
                )}

                {isPracticeBank &&
                  !practice.loading &&
                  (practice.failed || practice.noneLeft || !practice.skill) && (
                    <div className="practice-empty-state">
                      <div className="practice-empty-icon">
                        <Inbox size={36} />
                      </div>
                      <div>
                        <h2 className="mb-1 text-lg font-bold text-white/80">
                          {practice.failed ? t("practiceErrorTitle") : t("noPracticeExercise")}
                        </h2>
                        <p className="mx-auto max-w-xs text-sm text-white/80">
                          {practice.failed ? t("practiceExerciseLoadFailed") : t("noPracticeExerciseDesc")}
                        </p>
                      </div>
                      <div className="flex flex-wrap justify-center gap-2">
                        {practice.failed && practice.skill && (
                          <button type="button" onClick={practice.retry} className="min-h-11 practice-cta-btn">
                            <RotateCcw size={16} aria-hidden="true" />
                            {t("retry")}
                          </button>
                        )}
                        <button type="button" onClick={practice.backToCard} className="min-h-11 practice-cta-btn">
                          {t("practiceBack")}
                        </button>
                      </div>
                    </div>
                  )}

                {/* Practice: a porta de arranque, antes do exercício. */}
                {isPracticeBank && practice.skill && practice.waitingToStart && (
                  <ReadyGate
                    variant="indigo"
                    onSelect={handlePracticeReadyOption}
                    nativeLanguage={nativeLanguage}
                    userAvatar={userAvatar}
                    userNames={userNames}
                    botVoice={botVoice}
                  />
                )}

                {/* Placement: a porta de arranque. Num browser móvel sem a app
                    instalada o aviso toma o lugar dela, como nos cards do
                    exame e do Progress Check: o nivelamento corre o mesmo
                    guard, e um separador normal não garante o ecrã inteiro nem
                    a detecção de troca de app.

                    A `key` muda a cada recomeço do teste: a porta é outra, e
                    uma resposta do bot da tentativa anterior não transita. */}
                {isAssessmentMode &&
                  showAssessmentOptions &&
                  !testStarted &&
                  !placementLoading &&
                  (placementBlockedOnMobile ? (
                    <InstallAppNotice />
                  ) : (
                    <ReadyGate
                      key={`placement-${placementOpeningReplayToken}`}
                      variant="indigo"
                      onSelect={handleAssessmentOption}
                      nativeLanguage={nativeLanguage}
                      userAvatar={userAvatar}
                      userNames={userNames}
                      botVoice={botVoice}
                    />
                  ))}

                {/* Exame: a porta de arranque de cada módulo. A `key` é o
                    módulo: cada um abre com a porta limpa, sem a resposta do
                    bot ao "Give me a moment" do módulo anterior. */}
                {isExamMode && examStep === "confirm" && (
                  <ReadyGate
                    key={`exam-${currentModule}`}
                    variant="amber"
                    onSelect={handleReadyOption}
                    nativeLanguage={nativeLanguage}
                    userAvatar={userAvatar}
                    userNames={userNames}
                    botVoice={botVoice}
                  />
                )}

                {/* Progress Check: o mesmo, por módulo. */}
                {isProgressCheck && pcStep === "confirm" && (
                  <ReadyGate
                    key={`progress-check-${pcCurrentModule}`}
                    variant="amber"
                    onSelect={pcHandleReadyOption}
                    nativeLanguage={nativeLanguage}
                    userAvatar={userAvatar}
                    userNames={userNames}
                    botVoice={botVoice}
                  />
                )}

                {(pcStep === "loading" || pcStep === "scoring") && (
                  <div className="flex items-center gap-2 px-4 py-3 text-white/80 text-sm">
                    <Loader2 size={16} className="animate-spin" />
                    {pcStep === "scoring" ? t("scoringAnswers") : t("loadingEllipsis")}
                  </div>
                )}

                {/* Progress Check: erro ou período de espera. */}
                {isProgressCheck && pcStep === "error" && pcErrorMessage && (
                  <AssessmentErrorPanel
                    message={pcErrorMessage}
                    cooldownUntil={pcCooldownUntil}
                    returnLabel={t("returnToDashboard")}
                    onReturn={() => void leaveAssessmentToDashboard()}
                  />
                )}

                {/* Exame: erro ao carregar, começar ou submeter. A mensagem
                    aparece no chat. */}
                {isExamMode && examStep === "error" && (
                  <AssessmentErrorPanel
                    returnLabel={t("returnToDashboard")}
                    onReturn={() => void leaveAssessmentToDashboard()}
                  />
                )}

                {/* Progress Check: exercício actual com o cabeçalho de progresso. */}
                {isProgressCheck &&
                  pcStep === "exercises" &&
                  pcExercises.length > 0 &&
                  pcCurrentExercise && (
                    <ExerciseWithProgress
                      currentIndex={pcCurrentExerciseIndex}
                      total={pcExercises.length}
                    >
                      <ProgressCheckExercise
                        key={pcCurrentExercise.exercise_number}
                        exercise={pcCurrentExercise}
                        exerciseIndex={pcCurrentExerciseIndex + 1}
                        sessionId={pcSessionId}
                        answers={pcAnswers}
                        onSelect={pcOnSelect}
                        onComplete={pcShowNextExercise}
                        audioPlaysUsed={pcAudioPlaysUsed}
                        onAudioPlay={pcRecordAudioPlay}
                      />
                    </ExerciseWithProgress>
                  )}

                {/* Exame: exercício actual com o cabeçalho de progresso. */}
                {isExamMode &&
                  examStep === "exercises" &&
                  examExercises.length > 0 &&
                  currentExamExercise && (
                    <ExerciseWithProgress
                      currentIndex={currentExerciseIndex}
                      total={uniqueExerciseParts.length}
                    >
                      <ExamExercise
                        key={currentExamPartNum}
                        exercise={currentExamExercise}
                        exerciseIndex={currentExerciseIndex + 1}
                        answers={examAnswers}
                        onSelect={setExamAnswer}
                        audioPlaysUsed={audioPlaysUsed}
                        onAudioPlay={recordAudioPlay}
                        level={
                          examLessonContext?.examContext?.level ?? level ?? ""
                        }
                        sessionId={sessionId}
                      />
                    </ExerciseWithProgress>
                  )}

                {/* Resposta do bot a carregar. */}
                {(isLoading || placementLoading) && <TypingIndicator />}

                {/* Placement: a pergunta actual no mesmo bloco dos exercícios
                do exame e do Progress Check. O cabeçalho mostra só "Question
                N" e uma barra por pergunta já vista — o teste é adaptativo e o
                total não é conhecido no início. Ao começar, as mensagens da
                conversa são limpas: o teste ocupa o bloco. */}
                {isAssessmentMode &&
                  testStarted &&
                  currentQuestion &&
                  !placementCompleted &&
                  !isLoading &&
                  !placementLoading && (
                    <ExerciseWithProgress
                      key={placementQuestionNumber}
                      currentIndex={Math.max(placementQuestionNumber - 1, 0)}
                      total={placementQuestionNumber}
                      labelKey="questionLabel"
                      hideTotal
                    >
                      <PlacementQuestionCard
                        question={currentQuestion}
                        shuffledOptions={shuffledPlacementOptions}
                        onSelectOption={(key) => submitAssessmentAnswer(key)}
                        inputText={inputText}
                        onInputChange={setInputText}
                        onSend={onSend}
                      />
                    </ExerciseWithProgress>
                  )}
              </div>

              {/* Botões por cima do fim da conversa: voltar ao exercício da
                  aula quando o cartão saiu de vista, e conteúdo novo abaixo
                  com o aluno a ler mais acima. */}
              {(hasNewBelow || practiceCardSide !== null) && (
                <div className="relative h-0">
                  <div className="absolute bottom-3 left-1/2 z-30 flex -translate-x-1/2 flex-col items-center gap-2">
                    {practiceCardSide !== null && (
                      <button
                        type="button"
                        onClick={scrollToPracticeExercise}
                        className="flex min-h-11 items-center gap-2 whitespace-nowrap rounded-full border border-white/40 bg-[rgba(10,14,26,0.92)] px-4 text-sm font-bold text-white shadow-xl backdrop-blur-xl transition-colors hover:bg-white/10"
                      >
                        {practiceCardSide === "above" ? (
                          <ArrowUp size={16} aria-hidden="true" />
                        ) : (
                          <ArrowDown size={16} aria-hidden="true" />
                        )}
                        {t("practiceBackToExercise")}
                      </button>
                    )}
                    {hasNewBelow && (
                      <button
                        type="button"
                        onClick={scrollChatToBottom}
                        className="flex min-h-11 items-center gap-2 whitespace-nowrap rounded-full border border-indigo-200/60 bg-indigo-700 px-4 text-sm font-black uppercase tracking-wider text-white shadow-xl transition-colors hover:bg-indigo-800"
                      >
                        <ArrowDown size={16} aria-hidden="true" />
                        {t("newMessagesBelow")}
                      </button>
                    )}
                  </div>
                </div>
              )}

              {/* Conversa ao lado da tarefa, em ecrãs estreitos: uma folha por
                  cima da caixa de texto, com a tarefa ainda à vista. Fechada,
                  fica o botão que a reabre. */}
              {asidePanel && !isWide && asidePanel.open && (
                <AsideConversation
                  events={asidePanel.items}
                  pending={asidePanel.pending}
                  typing={asidePanel.typing}
                  layout="sheet"
                  onClose={() => asidePanel.setOpen(false)}
                  onUseSentence={setInputText}
                  nativeLanguage={nativeLanguage}
                  userAvatar={userAvatar}
                  userNames={userNames}
                  botVoice={botVoice}
                />
              )}
              {asidePanel && !asidePanel.open && asidePanel.count > 0 && (
                <AsideReopenButton count={asidePanel.count} onOpen={() => asidePanel.setOpen(true)} />
              )}

              {/* Caixa de texto da lição, do free talk e da aula de exercícios
                  (presa ao exercício actual). */}
              {!isAssessmentMode && !isExamMode && !isProgressCheck && !isReviewMode && (
                <ChatInputFooter
                  inputText={inputText}
                  onInputChange={setInputText}
                  onSend={isPracticeBank ? onPracticeSend : isScriptLesson ? onScriptSend : onSend}
                  placeholder={
                    isPracticeBank
                      ? t("practiceLessonPlaceholder")
                      : isScriptLesson
                        ? t(script.state?.waiting === "open" ? "scriptPlaceholderAnswer" : "scriptPlaceholderAsk")
                        : undefined
                  }
                  inputDisabled={
                    (isScriptLesson && (script.busy || !script.state || script.state.done || lessonCompleted)) ||
                    (isLessonMode && !isScriptLesson) ||
                    conversationBlocked ||
                    (isPracticeBank && !practice.canSend) ||
                    // Portas de arranque: enquanto os botões estiverem no ecrã,
                    // a única coisa a fazer é escolher um deles.
                    scriptGateOpen ||
                    (isPracticeBank && !!practice.skill && practice.waitingToStart)
                  }
                />
              )}

              {/* Exame: navegação entre exercícios, fora da área de scroll. Com
              um áudio a tocar, cada acção pede confirmação primeiro. */}
              {isExamMode &&
                examStep === "exercises" &&
                currentExamExercise && (
                  <ExerciseNavigationBar
                    exerciseLabel={t("exerciseLabel")}
                    finishLabel={t("submitModule")}
                    currentIndex={currentExerciseIndex}
                    isLast={isLastExamExercise}
                    onPrevious={() => runAfterAudioCheck(showPreviousExercise)}
                    onNext={() => runAfterAudioCheck(showNextExercise)}
                    onFinish={() => runAfterAudioCheck(() => setShowSubmitModal(true))}
                  />
                )}

              {/* Progress Check: navegação entre exercícios; no último, termina
              o módulo (advanceModule). Com um áudio a tocar, cada acção pede
              confirmação primeiro. */}
              {isProgressCheck &&
                pcStep === "exercises" &&
                pcCurrentExercise && (
                  <ExerciseNavigationBar
                    exerciseLabel={t("exerciseLabel")}
                    finishLabel={t("finishModule")}
                    currentIndex={pcCurrentExerciseIndex}
                    isLast={isLastPcExercise}
                    onPrevious={() => runAfterAudioCheck(pcShowPreviousExercise)}
                    onNext={() => runAfterAudioCheck(pcShowNextExercise)}
                    onFinish={() => runAfterAudioCheck(() => void pcAdvanceModule())}
                  />
                )}

            </div>

            {/* Conversa ao lado da tarefa, em ecrãs largos: coluna à direita,
                só quando o aluno pergunta (hooks/chat/lesson/useAsideConversation.ts). */}
            {asidePanel && isWide && asidePanel.open && (
              <AsideConversation
                events={asidePanel.items}
                pending={asidePanel.pending}
                typing={asidePanel.typing}
                layout="panel"
                onClose={() => asidePanel.setOpen(false)}
                onUseSentence={setInputText}
                nativeLanguage={nativeLanguage}
                userAvatar={userAvatar}
                userNames={userNames}
                botVoice={botVoice}
              />
            )}
          </div>

        </main>
      </div>

      {/* Cálculo do resultado final (exame e placement). */}
      <CalculatingResultsModal
        isOpen={showCalculatingModal || showCalculatingResults}
        title={
          showCalculatingResults
            ? t("examCalculatingResults")
            : t("placementCalculating")
        }
        subtitle={
          showCalculatingResults
            ? t("examAnalysingExam")
            : t("placementAnalysingResponses")
        }
      />

      {/* O teste fechou sem resultado: ou o tempo acabou sem uma única
          resposta, ou o servidor não chegou a fechar a tentativa. Nos dois
          casos não há nível apurado — a tentativa só passa a existir no fecho
          —, e em vez do cartão do nível vai o aviso e a oferta de recomeçar.
          O texto distingue os dois; a saída é a mesma. */}
      {isAssessmentMode && (
        <AlertModal
          isOpen={placementCompleted && placementEndedWithoutResult}
          onClose={restartPlacement}
          title={t(
            placementEndedWithoutAnswers
              ? "placementNoAnswersTitle"
              : "placementLostTitle",
          )}
          body={t(
            placementEndedWithoutAnswers
              ? "placementNoAnswersBody"
              : "placementLostBody",
          )}
          labelledBy="placement-no-answers-modal-title"
          cta={{ label: t("placementTryAgain"), onClick: restartPlacement }}
        />
      )}

      {/* Resultado do placement. */}
      <PlacementResultModal
        isOpen={showResultModal}
        level={estimatedLevel}
        persisting={persistingResult}
        failed={persistFailed}
        usernameTaken={persistUsernameTaken}
        onStartLearning={() => void startLearningAfterPlacement()}
      />

      {/* Resultado do exame. */}
      {isExamMode && examResult && (
        <ExamResultsModal
          result={examResult}
          level={level ?? "C2"}
          username={displayName || undefined}
        />
      )}

      {/* Resultado do Progress Check. */}
      {isProgressCheck && pcStep === "completed" && pcResult && (
        <ProgressCheckResultsModal result={pcResult} unitCode={unitId ?? ""} />
      )}

      {/* Conclusão do step da lição (nunca no modo revisão). */}
      {isLessonMode && !isReviewMode && showLessonCompleteModal && (
        <LessonStepCompleteModal
          isOpen={showLessonCompleteModal}
          completedStepTitle={
            activeStepId && STEP_CONFIG[activeStepId]
              ? t(STEP_CONFIG[activeStepId].labelKey)
              : lessonName
          }
          completedStepLabelKey={activeStepId ? (STEP_CONFIG[activeStepId]?.labelKey ?? null) : null}
          report={lessonCompleteReport}
          fallback={t("lessonCompleteFallback")}
          nextStepId={lessonCompleteNextStepId}
          nextUnderConstruction={lessonCompleteNextUnderConstruction}
          onReturn={() => navigate("/dashboard/lessons")}
        />
      )}

      {/* Conclusão de um exercício do Practice: o bot já fechou o exercício e o
          servidor já gravou a conclusão. Um botão só, de volta à lista. */}
      {isPracticeBank && practice.completed && (
        <PracticeExerciseCompleteModal
          isOpen
          topic={practice.completed.topic}
          score={practice.completed.score}
          feedback={practice.completed.feedback}
          onReturn={practice.backToCard}
        />
      )}

      {/* Cancelamento pelo guard de integridade (exame, Progress Check e placement). */}
      {(isExamMode || isProgressCheck || isAssessmentMode) && (
        <AssessmentAbandonedModal
          isOpen={
            isAssessmentMode
              ? placementIsAbandoned
              : isProgressCheck
                ? pcStep === "abandoned"
                : isAbandoned
          }
          kind={isAssessmentMode ? "placement" : isProgressCheck ? "progress_check" : "exam"}
          reason={
            isAssessmentMode
              ? placementAbandonReason
              : isProgressCheck
                ? pcAbandonReason
                : abandonReason
          }
          cooldownUntil={exitCooldownUntil}
          onReturn={() => {
            // O teste de nivelamento recomeça aqui mesmo, pela conversa da
            // explicação: o aluno está a meio da configuração e o dashboard
            // está atrás dela. A tentativa cancelada não deixou registo, por
            // isso pode voltar a fazê-lo de imediato.
            if (isAssessmentMode) {
              restartPlacement();
              return;
            }
            // Navegação dentro da aplicação: a sessão já foi marcada como
            // abandonada pelo guard, e um reload completo dispararia o aviso
            // de saída do browser.
            navigate("/dashboard/lessons", { replace: true });
          }}
        />
      )}

      {/* Confirmação de submissão do módulo do exame. */}
      {isExamMode && (
        <SubmitModuleModal
          isOpen={showSubmitModal}
          timerSeconds={examTimer.timerSeconds}
          onSubmit={handleSubmit}
          onReview={() => setShowSubmitModal(false)}
        />
      )}

      {/* Tempo esgotado (exame, Progress Check e placement). */}
      {(isExamMode || isProgressCheck || isAssessmentMode) && (
        <TimeExpiredModal
          isOpen={
            isExamMode
              ? examTimeExpired
              : isProgressCheck
                ? pcTimeExpired
                : placementTimeExpired
          }
          message={
            isExamMode || isProgressCheck
              ? t("moduleTimeRanOut")
              : t("placementTimeRanOut")
          }
          onContinue={
            isExamMode
              ? dismissExamTimeExpired
              : isProgressCheck
                ? dismissPcTimeExpired
                : dismissPlacementTimeExpired
          }
        />
      )}

      {/* Falhas do teste de nivelamento: o arranque, o envio de uma resposta
          e a pergunta seguinte. Um aviso de cada vez, que se fecha — durante
          a prova a conversa está vazia e o bloco do exercício é o ecrã
          todo, por isso um erro escrito no chat ficaria lá até ao fim. */}
      {isAssessmentMode && (
        <AlertModal
          isOpen={placementErrorKey !== null}
          onClose={dismissPlacementError}
          title={t("placementProblemTitle")}
          body={placementErrorKey ? t(placementErrorKey) : ""}
          labelledBy="placement-error-modal-title"
          /* Recomeçar é a saída de quem vê que a ligação não volta: o relógio
             não pára enquanto se espera. Fechar o aviso deixa a pergunta onde
             está, para responder outra vez — o servidor nunca recebeu a
             resposta, por isso o estado do teste está intacto. */
          cta={{ label: t("placementRestart"), onClick: restartPlacement }}
        />
      )}

      {/* Áudio a tocar antes de navegar ou de trocar de leitor (exame e Progress Check). */}
      {(isExamMode || isProgressCheck) && (
        <AudioPlayingWarningModal
          isOpen={pendingAudioAction !== null}
          kind={pendingAudioAction?.kind}
          onContinue={() => {
            pendingAudioAction?.run();
            setPendingAudioAction(null);
          }}
          onStay={() => setPendingAudioAction(null)}
        />
      )}

      {/* Carregamento inicial do free talk. */}
      <FreeTalkLoadingModal
        isFreeTalkMode={isFreeTalkMode}
        hasNoMessages={messages.length === 0}
        isLoading={isLoading}
      />

      {/* Confirmação de saída. */}
      <ExitChatModal
        isOpen={showExitModal}
        loading={exitLoading}
        copy={modalCopy}
        canDismiss={!conversationBlocked}
        onConfirm={handleConfirmExit}
        onDismiss={() => setShowExitModal(false)}
      />
    </div>
  );
};

export default ChatInterface;
