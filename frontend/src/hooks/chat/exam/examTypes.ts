/**
 * src/hooks/chat/exam/examTypes.ts
 *
 * Tipos públicos do exame de nível: exercício, estado do fluxo, resultado,
 * parâmetros e objecto devolvido por `useExamFlow`.
 */
import type { AbandonReason } from "../assessment/useAssessmentGuard";
import type { MessageType, LessonContext } from "../../../types";
import type { CallLLMParams } from "../useChatMessages";
import type { ModuleTimer } from "../assessment/useModuleTimer";
import type { ReadyGateOutcome } from "../../../components/chat/ReadyGate";

/** Exercício de um módulo, como vem de POST /api/exam/start/. */
export interface ExamExercise {
  /** Número do exercício dentro do módulo (a partir de 1). */
  exercise_number: number;
  /** Tipo do exercício; escolhe o componente que o apresenta. */
  exercise_type: string;
  /** Instruções mostradas ao candidato. */
  instructions: string;
  /** Conteúdo do exercício, sem as respostas certas. */
  content: Record<string, unknown>;
}

/**
 * Estado do fluxo:
 * - "idle": ainda não arrancou;
 * - "loading": a carregar a introdução ou os exercícios de um módulo;
 * - "welcome" e "instructions": a mostrar as mensagens antes de um módulo;
 * - "confirm": à espera de "I'm ready";
 * - "exercises": o candidato está a responder;
 * - "submitted": módulo em pontuação, exame concluído ou abandonado;
 * - "error": pedido falhado.
 */
export type ExamFlowStep =
  | "idle"
  | "loading"
  | "welcome"
  | "instructions"
  | "confirm"
  | "exercises"
  | "submitted"
  | "error";

/** Resultado final do exame, mostrado no modal de resultado. */
export interface ExamResultData {
  /** true quando foi certificado um nível (o pedido ou o anterior). */
  passed: boolean;
  /** Percentagem final calculada pelo backend. */
  percentage: number;
  /** Nível desbloqueado no roadmap; null quando nenhum foi desbloqueado. */
  nextLevel: string | null;
  /** Pontuação do Listening (0–100); null quando não foi pontuado. */
  listeningScore: number | null;
  /** Pontuação do Reading & Use of English (0–100); null quando não foi pontuado. */
  readingScore: number | null;
  /** Pontuação do Writing (0–100); null quando não foi pontuado. */
  writingScore: number | null;
  /** Pontuação do Speaking (0–100); null quando não foi pontuado. */
  speakingScore: number | null;
  /** Percentagem convertida para a escala Cambridge do nível do exame. */
  cambridgeScaleScore: number;
  /** Nível certificado; pode ser o anterior ao pedido, ou null. */
  certifiedLevel: string | null;
  /** true quando o nível certificado é o nível do exame. */
  reachedTargetLevel: boolean;
  /**
   * true quando existe feedback escrito. O texto não vem nesta resposta; o
   * modal indica onde o consultar.
   */
  detailedFeedbackAvailable?: boolean;
}

/** Parâmetros de `useExamFlow`. */
export interface ExamFlowParams {
  /** true na rota do exame de nível. */
  isExamMode: boolean;
  /** Nível CEFR do exame. */
  level: string;
  /** Variante do inglês ("UK" ou "US"). */
  variant: string;
  /** Primeiro módulo (por omissão "listening"). */
  module?: string;
  /** Escreve a conversa, onde entram as mensagens do exame. */
  setMessages: React.Dispatch<React.SetStateAction<MessageType[]>>;
  /** Liga e desliga o indicador de escrita entre as mensagens. */
  setIsLoading: (loading: boolean) => void;
  /** Pede ao /api/chat/ as mensagens de abertura de cada módulo. */
  callLLM: (params: CallLLMParams) => Promise<string>;
  /** Modo do chat enviado ao modelo. */
  chatMode: string;
  /** Identificador da unidade enviado ao modelo. */
  unitId: string | null;
  /** Primeiro nome do candidato, usado nas boas-vindas. */
  firstName?: string;
  /**
   * Temporizador do módulo (`useModuleTimer`, criado pelo componente). O
   * fluxo inicia-o, pára-o e define a duração de cada módulo.
   */
  timer: ModuleTimer;
  /**
   * Apaga as contagens de reproduções de áudio (`useAudioPlays`, criado pelo
   * componente); chamado quando começa um módulo.
   */
  resetAudioPlays: () => void;
}

/** Estado e acções devolvidos por `useExamFlow`. */
export interface ExamFlowReturn {
  /** Sessão criada no primeiro "I'm ready"; null antes disso. */
  sessionId: number | null;
  /** O momento do exame, que decide o que a página desenha. */
  examStep: ExamFlowStep;
  /** Contexto enviado ao modelo e usado pelo cabeçalho do chat. */
  examLessonContext: LessonContext | null;
  /** Exercícios do módulo actual. */
  examExercises: ExamExercise[];
  /** Índice do exercício visível em `uniqueExerciseParts`. */
  currentExerciseIndex: number;
  /** Números de exercício distintos do módulo actual, por ordem. */
  uniqueExerciseParts: number[];
  /** Grava as respostas e passa ao exercício seguinte, se existir. */
  showNextExercise: () => void;
  /** Volta ao exercício anterior, se existir. */
  showPreviousExercise: () => void;
  /**
   * Respostas do módulo actual. A chave é "{exercise_number}-{pergunta}",
   * o mesmo formato usado na pontuação do backend. Apagadas quando começa
   * um módulo.
   */
  examAnswers: Record<string, string>;
  /** Grava a resposta de uma pergunta. */
  setExamAnswer: (questionKey: string, answer: string) => void;
  /** Módulo em que o exame está ("listening", "reading", ...). */
  currentModule: string;
  /**
   * Resposta ao ecrã de confirmação, para o `ReadyGate`. "ready" começa o
   * módulo e o temporizador (antes do primeiro módulo pede fullscreen e cria
   * a sessão); o desfecho devolvido diz à porta o que o bot responde, e a
   * porta é que o desenha, por baixo dos botões.
   */
  handleReadyOption: (
    option: "ready" | "more_time",
  ) => Promise<ReadyGateOutcome>;
  /**
   * Pontua o módulo actual e começa o seguinte ou, no último módulo,
   * conclui o exame e mostra o resultado.
   */
  handleSubmit: () => Promise<void>;
  /** Mostra o modal de confirmação de submissão do módulo. */
  showSubmitModal: boolean;
  /** Abre e fecha o modal de confirmação de submissão. */
  setShowSubmitModal: (v: boolean) => void;
  /**
   * true depois de o tempo do módulo chegar a 0 no step "exercises". Nesse
   * momento `handleSubmit` já foi chamado; o valor serve para mostrar o
   * aviso de tempo esgotado.
   */
  timeExpired: boolean;
  /** Fecha o aviso de tempo esgotado. */
  dismissTimeExpired: () => void;
  /** true depois de o guard detectar abandono. */
  isAbandoned: boolean;
  /** Motivo do abandono; null sem abandono. */
  abandonReason: AbandonReason | null;
  /**
   * Cancela a sessão por saída pedida pelo aluno no X do cabeçalho: avisa o
   * backend com `manual_exit`. Chamar antes de largar o ecrã inteiro.
   */
  /**
   * Cancela por saída pedida no X do cabeçalho. Devolve true quando tomou
   * conta da saída (havia sessão: a tentativa é cancelada e o aviso de
   * cancelamento toma o ecrã) e false quando não havia nada criado — aí a
   * saída segue o caminho normal.
   */
  abandonOnExit: () => Promise<boolean>;
  /** Resultado final; null até o exame ser concluído. */
  examResult: ExamResultData | null;
  /** true enquanto o resultado final está a ser calculado. */
  showCalculatingResults: boolean;
}
