/**
 * src/components/chat/chatHeaderState.ts
 *
 * Funções puras que decidem o que o `ChatHeader` mostra em cada modo do
 * chat: título, barra de progresso, botão de saída e temporizador.
 */
import type { ChatHeaderMode } from "../../types";
import type { ExamFlowStep } from "../../hooks/chat/exam/examTypes";
import type { ProgressCheckFlowStep } from "../../hooks/chat/progress_check/progressCheckTypes";
import { stripProgressCheckSuffix } from "../../hooks/chat/progress_check/progressCheckMessages";

/** O que é preciso saber para decidir se a barra de progresso aparece. */
interface HeaderProgressParams {
  /** true na rota do exame de nível. */
  isExamMode: boolean;
  /** Em que ponto do exame se está. */
  examStep: ExamFlowStep;
  /** true no teste de nivelamento. */
  isAssessmentMode: boolean;
  /** true depois de o teste de nivelamento arrancar. */
  testStarted: boolean;
  /** true na rota de uma lição. */
  isLessonMode: boolean;
  /** O modo do cabeçalho, que decide o resto do seu conteúdo. */
  headerMode: ChatHeaderMode;
  /** true depois de a lição ou o Progress Check arrancarem. */
  lessonStarted: boolean;
}

/**
 * A barra de progresso só aparece depois de as perguntas começarem: no
 * exame, durante os exercícios; no placement, depois de começar o teste; no
 * Progress Check, depois de `lessonStarted`. Na lição não aparece no
 * cabeçalho: o progresso do step enche o segmento do step actual na barra
 * dos steps (LessonStepBar). No free talk, nunca aparece.
 */
export function shouldShowHeaderProgress({
  isExamMode,
  examStep,
  isAssessmentMode,
  testStarted,
  headerMode,
  lessonStarted,
}: HeaderProgressParams): boolean {
  return isExamMode
    ? examStep === "exercises"
    : isAssessmentMode
      ? testStarted
      : headerMode === "progress_check"
        ? lessonStarted
        : false;
}

/**
 * O botão de saída existe na lição, no exame, no Progress Check e no free
 * talk. Com o resultado de uma avaliação no ecrã — do exame ou do Progress
 * Check — desaparece: a única saída é o botão do modal, que é quem sai do ecrã
 * inteiro e apaga o marcador de resultado pendente. O placement não tem botão
 * de saída.
 */
export function canExitFromHeader(
  headerMode: ChatHeaderMode,
  hasAssessmentResult: boolean,
): boolean {
  if ((headerMode === "exam" || headerMode === "progress_check") && hasAssessmentResult) return false;
  return (
    headerMode === "lesson" ||
    headerMode === "exam" ||
    headerMode === "progress_check" ||
    headerMode === "free-talk"
  );
}

/** Valores de um temporizador de módulo (ver `useModuleTimer`). */
interface TimerValues {
  /** Segundos que faltam. */
  timerSeconds: number;
  /** Duração total do módulo, em segundos. */
  timerTotal: number;
  /** Fracção já decorrida, de 0 a 1. */
  timerProgress: number;
}

/** Os três temporizadores possíveis e o estado que diz qual está a correr. */
interface HeaderTimerParams {
  /** true na rota do exame de nível. */
  isExamMode: boolean;
  /** Em que ponto do exame se está. */
  examStep: ExamFlowStep;
  /** O temporizador do módulo do exame. */
  examTimer: TimerValues;
  /** true na rota do Progress Check. */
  isProgressCheck: boolean;
  /** Em que ponto do Progress Check se está. */
  pcStep: ProgressCheckFlowStep;
  /** O temporizador do módulo do Progress Check. */
  pcTimer: TimerValues;
  /** true no teste de nivelamento. */
  isAssessmentMode: boolean;
  /** true depois de o teste de nivelamento arrancar. */
  testStarted: boolean;
  /** O temporizador do teste de nivelamento. */
  placementTimer: TimerValues;
}

/** Temporizador mostrado no cabeçalho; campos `undefined` escondem-no. */
export interface HeaderTimer {
  /** Segundos que faltam; undefined esconde os algarismos. */
  seconds: number | undefined;
  /** Duração total do módulo; undefined esconde a barra. */
  total: number | undefined;
  /** Fracção já decorrida; undefined deixa a barra parada. */
  progress: number | undefined;
}

/**
 * Escolhe o temporizador do modo activo. Os segundos e o progresso só são
 * mostrados durante os exercícios do exame e do Progress Check, ou depois
 * de o placement começar; o total é passado em todo o modo.
 */
export function selectHeaderTimer({
  isExamMode,
  examStep,
  examTimer,
  isProgressCheck,
  pcStep,
  pcTimer,
  isAssessmentMode,
  testStarted,
  placementTimer,
}: HeaderTimerParams): HeaderTimer {
  const running =
    isExamMode && examStep === "exercises"
      ? examTimer
      : isProgressCheck && pcStep === "exercises"
        ? pcTimer
        : isAssessmentMode && testStarted
          ? placementTimer
          : undefined;
  const total = isExamMode
    ? examTimer.timerTotal
    : isProgressCheck
      ? pcTimer.timerTotal
      : isAssessmentMode
        ? placementTimer.timerTotal
        : undefined;
  return {
    seconds: running?.timerSeconds,
    total,
    progress: running?.timerProgress,
  };
}

/** O que é preciso saber para montar o título do cabeçalho. */
interface HeaderTitleParams {
  /** O modo do cabeçalho, que decide a forma do título. */
  headerMode: ChatHeaderMode;
  /** Nome enviado pela página de origem (`ChatLocationState.lessonName`), se houver. */
  locationLessonName: string | null | undefined;
  /** Nível da avaliação, usado no título do exame; null fora dele. */
  level: string | null;
  /** true numa conversa livre. */
  isFreeTalk: boolean;
  /** true numa conversa aberta a partir do Practice, que ganha um prefixo. */
  isPracticeMode: boolean;
  /** A função de tradução da língua activa. */
  t: (key: string) => string;
}

/** Marcador que a tradução de practiceChatTitle põe onde entra o nome. */
const NAME_MARK = "{name}";

/**
 * Título do cabeçalho do chat, na língua da interface. É só para o ecrã: o
 * `lessonName` de `useChatSession`, que vai para os prompts e para os
 * painéis da lição, fica como está.
 *
 * - placement: "English Placement";
 * - exame: "<nível> Level Exam";
 * - Progress Check: "<unidade> — Progress Check" (só "Progress Check" sem
 *   unidade);
 * - lição e free talk: o nome recebido, ou "Free Talk"/"New Lesson" sem
 *   nome; no modo prática, com o prefixo "Practice:".
 */
export function chatHeaderTitle({
  headerMode,
  locationLessonName,
  level,
  isFreeTalk,
  isPracticeMode,
  t,
}: HeaderTitleParams): string {
  if (headerMode === "assessment") return t("placementChatTitle");
  if (headerMode === "exam") {
    return level ? `${level} ${t("levelExamSuffix")}` : t("levelExamSuffix");
  }
  if (headerMode === "progress_check") {
    const unit = stripProgressCheckSuffix(locationLessonName ?? "");
    return unit ? `${unit} — ${t("progressCheck")}` : t("progressCheck");
  }
  const name =
    locationLessonName || t(isFreeTalk ? "freeTalkChatTitle" : "newLessonChatTitle");
  return isPracticeMode ? t("practiceChatTitle").replace(NAME_MARK, name) : name;
}

/**
 * O título de uma conversa aberta a partir do Practice, partido em três: o
 * prefixo, na língua da interface; o que está a ser praticado — a palavra do
 * dia, o tema guardado ou o tema da sugestão, em inglês —, que o cabeçalho
 * desenha destacado; e o resto. Fora do modo prática e nas avaliações
 * devolve null, e o cabeçalho desenha o `chatHeaderTitle` inteiro.
 *
 * O corte sai do marcador {name} no texto da tradução, que o põe em sítios
 * diferentes conforme a língua. Procurá-lo no título já montado acertaria na
 * primeira ocorrência, que pode estar dentro do prefixo.
 */
export function practiceTitleParts({
  headerMode,
  locationLessonName,
  isFreeTalk,
  isPracticeMode,
  t,
}: HeaderTitleParams): { prefix: string; practised: string; suffix: string } | null {
  if (!isPracticeMode) return null;
  if (headerMode === "assessment" || headerMode === "exam" || headerMode === "progress_check") {
    return null;
  }
  const practised =
    locationLessonName || t(isFreeTalk ? "freeTalkChatTitle" : "newLessonChatTitle");
  const template = t("practiceChatTitle");
  const at = template.indexOf(NAME_MARK);
  // Uma tradução a que falte o {name} não tem o que destacar.
  if (at < 0) return null;
  return {
    prefix: template.slice(0, at),
    practised,
    suffix: template.slice(at + NAME_MARK.length),
  };
}
