/**
 * src/hooks/chat/progress_check/progressCheckTypes.ts
 *
 * Tipos públicos de `useProgressCheckFlow`: estado do fluxo, resultado,
 * parâmetros e objecto devolvido.
 */
import type { ProgressCheckExercise } from "../../../components/chat/assessment/progress_check/ProgressCheckExercise";
import type { MessageType } from "../../../types";
import type { CallLLMParams } from "../useChatMessages";
import type { ModuleTimer } from "../assessment/useModuleTimer";
import type { AbandonReason } from "../assessment/useAssessmentGuard";
import type { ReadyGateOutcome } from "../../../components/chat/ReadyGate";

/**
 * Estado do fluxo:
 * - "idle": ainda não arrancou;
 * - "loading": a carregar a introdução ou os exercícios de um módulo;
 * - "confirm": à espera de "I'm ready" antes de um módulo;
 * - "exercises": o aluno está a responder;
 * - "scoring": a pontuar o módulo e, no último, a concluir;
 * - "module_complete": o módulo não tem exercícios;
 * - "completed": resultado final disponível em `result`;
 * - "error": pedido falhado ou período de espera activo;
 * - "abandoned": cancelado pelo guard de integridade.
 */
export type ProgressCheckFlowStep =
  | "idle"
  | "loading"
  | "confirm"
  | "exercises"
  | "scoring"
  | "module_complete"
  | "completed"
  | "error"
  | "abandoned";

/** Resultado final devolvido por POST /api/progress-check/complete/. */
export interface ProgressCheckResult {
  /** Média das pontuações dos módulos, ponderada pelos pesos do nível. */
  score: number;
  /** true quando `score` é igual ou superior a `threshold`. */
  passed: boolean;
  /**
   * Pontuação de cada módulo. O backend só conclui o Progress Check com
   * os quatro módulos pontuados.
   */
  moduleScores: Record<string, number | null>;
  /** Pontuação mínima para aprovar. */
  threshold: number;
  /**
   * true quando existe feedback escrito para este Progress Check. O
   * feedback não vem nesta resposta; o modal de resultado usa este valor
   * para indicar onde o consultar.
   */
  feedbackAvailable: boolean;
}

/** Parâmetros de `useProgressCheckFlow`. */
export interface ProgressCheckFlowParams {
  /**
   * true na rota do Progress Check. Só neste modo o fluxo arranca e o
   * resultado pendente é reposto.
   */
  isProgressCheckMode: boolean;
  /** Código da unidade (CurriculumUnit.code). */
  unitCode: string;
  /** Variante do inglês ("UK" ou "US"). */
  variant: string;
  /**
   * Nível CEFR (ex.: "B1"). Define a duração de cada módulo. A rota do
   * Progress Check não o traz, e por isso pode chegar vazio: nesse caso o
   * fluxo tira-o do prefixo do código da unidade (`A1_U1`), que é o que
   * mantém as durações certas no cronómetro e nas mensagens.
   */
  level: string;
  /**
   * Título mostrado no cabeçalho do chat, no formato
   * "<título da unidade> — Progress Check". Usado nas mensagens do bot.
   */
  unitLabel?: string;
  /** Número da unidade dentro do nível, usado nas mensagens do bot. */
  unitOrder?: number | null;
  /** Escreve a conversa, onde entram as mensagens do Progress Check. */
  setMessages: React.Dispatch<React.SetStateAction<MessageType[]>>;
  /** Liga e desliga o indicador de escrita entre as mensagens. */
  setIsLoading: (loading: boolean) => void;
  /** Pede ao /api/chat/ as mensagens de abertura. */
  callLLM: (params: CallLLMParams) => Promise<string>;
  /** Modo do chat enviado ao modelo. */
  chatMode: string;
  /** Identificador da unidade enviado ao modelo e ao aviso de unidade concluída. */
  unitId: string | null;
  /** Primeiro nome do aluno, usado nas boas-vindas. */
  firstName?: string;
  /**
   * Ordem dos módulos. Por omissão: Listening, Reading & Use of English,
   * Writing e Speaking. O backend só conclui o Progress Check depois de
   * pontuados estes quatro módulos.
   */
  moduleOrder?: string[];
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

/** Estado e acções devolvidos por `useProgressCheckFlow`. */
export interface ProgressCheckFlowReturn {
  /** O momento do Progress Check, que decide o que a página desenha. */
  step: ProgressCheckFlowStep;
  /** Sessão criada no primeiro "I'm ready"; null antes disso. */
  sessionId: number | null;
  /** Exercícios do módulo actual. */
  exercises: ProgressCheckExercise[];
  /** Índice do exercício visível em `exercises`. */
  currentExerciseIndex: number;
  /**
   * Respostas do módulo actual. A chave é "{exercise_number}-{item}" e o
   * valor é a opção escolhida, uma lista separada por vírgulas ou texto
   * livre, conforme o tipo de exercício. Apagadas quando começa um módulo.
   */
  answers: Record<string, string>;
  /** Grava a resposta de uma pergunta. */
  onSelect: (questionKey: string, value: string) => void;
  /** Mensagem mostrada no step "error". */
  errorMessage: string | null;
  /**
   * Data ISO 8601 a partir da qual é possível tentar de novo, quando o
   * backend recusa o arranque por período de espera; null caso contrário.
   */
  cooldownUntil: string | null;
  /** Grava as respostas e passa ao exercício seguinte, se existir. */
  showNextExercise: () => void;
  /** Volta ao exercício anterior, se existir. */
  showPreviousExercise: () => void;
  /**
   * Pontua o módulo actual e começa o seguinte ou, no último módulo,
   * conclui o Progress Check. Não avança se a pontuação falhar.
   */
  advanceModule: () => Promise<void>;
  /** Módulo em que o Progress Check está; null fora dos módulos. */
  currentModule: string | null;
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
   * true depois de o tempo do módulo chegar a 0 no step "exercises". Nesse
   * momento `advanceModule` já foi chamado; o valor serve para mostrar o
   * aviso de tempo esgotado.
   */
  timeExpired: boolean;
  /** Fecha o aviso de tempo esgotado. */
  dismissTimeExpired: () => void;
  /** Resultado final; null até o Progress Check ser concluído. */
  result: ProgressCheckResult | null;
  /** Motivo do abandono detectado pelo guard; null sem abandono. */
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
}
