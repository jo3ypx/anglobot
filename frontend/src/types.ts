/**
 * src/types.ts
 *
 * Os tipos partilhados por mais do que uma área da app: os níveis CEFR, as
 * mensagens do chat, as respostas do teste de nivelamento, o contexto de uma
 * lição e o estado que as rotas do chat levam consigo. Os tipos de uma área só
 * vivem ao lado dessa área.
 */

/* ─── CEFR ─────────────────────────────────────────────────────────────────── */

/** Os seis níveis, por ordem crescente. */
export const CEFR_LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"] as const;
/** Um dos valores de CEFR_LEVELS. */
export type CEFRLevel = (typeof CEFR_LEVELS)[number];

/* ─── CHAT INTERACTION MODES ──────────────────────────────────────────────── */

/** Modo enviado ao /api/chat/: o free talk (e a abertura do placement), o exame e o Progress Check. */
export type ChatInteractionMode = "free-talk" | "progress_check" | "level_exam";

/** O que o cabeçalho do chat mostra; cada modo tem título e botões próprios. */
export type ChatHeaderMode =
  | "assessment"
  | "lesson"
  | "progress_check"
  | "exam"
  | "free-talk"
  | "default";

/** Quem escreveu a mensagem. */
export type ChatSender = "ai" | "user";

/** Uma mensagem da conversa, tal como o ecrã a desenha. */
export interface MessageType {
  /** Identificador único na lista; string nas mensagens criadas no browser. */
  id: number | string;
  /** O texto da mensagem, já formatado. */
  text: string;
  /** Quem a escreveu. */
  sender: ChatSender;
  /**
   * Aviso de linguagem ofensiva decidido pelo servidor (o texto é da
   * interface). A mensagem do aluno que o causou e o aviso ficam fora do
   * histórico enviado ao modelo (`offRecord`).
   */
  notice?: { kind: "warning" | "meaning" | "blocked"; count: number; limit: number };
  /** Pista de voltar ao inglês: a mensagem do aluno em inglês. */
  hint?: { english: string };
  /** Fica fora do histórico enviado ao modelo. */
  offRecord?: boolean;
  /**
   * Pergunta livre a meio de um exercício (e a resposta): aparece na conversa
   * ao lado da tarefa, não por baixo do exercício (aula do Practice).
   */
  aside?: boolean;
}

/** Uma entrada do histórico enviado ao modelo. */
export interface LLMHistoryEntry {
  /** Quem falou, nos papéis que o modelo conhece. */
  role: "user" | "assistant";
  /** O texto dessa fala. */
  content: string;
}

/* ─── PLACEMENT ────────────────────────────────────────────────────────────── */

/** A competência que uma pergunta do teste de nivelamento mede. */
export type PlacementSkill =
  | "grammar"
  | "vocabulary"
  | "reading";

/** O formato de resposta de uma pergunta do teste de nivelamento. */
export type PlacementQuestionType =
  | "multiple_choice"
  | "open_gap_fill"
  | "controlled_gap_fill"
  | "reordering"
  | "short_answer";

/** Uma pergunta do teste de nivelamento, como o servidor a envia. */
export interface PlacementQuestion {
  /** Identificador da pergunta no banco. */
  id: number;
  /** O enunciado; as lacunas vêm marcadas como [[N]]. */
  question: string;
  /**
   * O formato de resposta. Hoje nenhuma linha de produção o lê — o
   * `PlacementQuestionCard` ramifica pela presença de `options` —, e vem no
   * payload para os quatro formatos de resposta escrita poderem chegar ao
   * browser sem mexer no servidor. O tipo aceita também `string` para um
   * formato que o browser ainda não conheça chegar na mesma.
   */
  question_type: PlacementQuestionType | string;
  /**
   * As opções, por letra; ausentes nos formatos de resposta escrita.
   *
   * O nível, a skill, o tema e os parâmetros IRT não vêm aqui: ficam no
   * servidor, que é onde o cálculo se faz (services/placement/
   * placement_engine.py: serialise_question).
   */
  options?: Record<string, string>;
}

/** Resposta de POST /api/placement/start/: o teste começou. */
export interface PlacementStartResponse {
  /** A sessão criada, que acompanha todas as respostas seguintes. */
  session_id: string;
  /** A primeira pergunta. */
  question: PlacementQuestion;
  /** O número dessa pergunta, a contar de 1. */
  question_number: number;
  /**
   * Capacidade estimada (theta, modelo IRT). O arranque devolve-a sempre, com
   * o valor inicial do motor (services/placement/placement_session.py:
   * placement_start).
   */
  theta: number;
  /**
   * Erro padrão da estimativa de theta. **O arranque não o envia**: sem
   * nenhuma resposta não há erro padrão que calcular, e só chega na resposta
   * final do teste (PlacementAnswerResponse).
   */
  sem?: number;
}

/** Uma linha do registo das perguntas já respondidas. */
export interface PlacementLogEntry {
  /** O nível CEFR da pergunta. */
  level: CEFRLevel;
  /** Se a resposta esteve certa. */
  correct: boolean;
  /** O formato de resposta da pergunta. */
  format: string;
  /** A competência medida, quando o servidor a envia. */
  skill?: PlacementSkill;
  /** O tema da pergunta, quando o servidor o envia. */
  topic?: string;
}

/**
 * Resposta de POST /api/placement/answer/.
 *
 * Com o teste a decorrer vêm quatro campos e mais nenhum: `completed`,
 * `next_question`, `question_number` e `total_questions`. A correcção de cada
 * resposta, o theta, o SEM, o nível estimado, o intervalo, a contagem de
 * acertos e o registo só chegam na resposta final — com o teste a correr,
 * saber se a anterior esteve certa dava para escolher a seguinte com o painel
 * de rede aberto (services/placement/placement_engine.py).
 */
export interface PlacementAnswerResponse {
  /** true quando esta resposta terminou o teste. */
  completed: boolean;
  /** Se a resposta esteve certa; só na resposta final. */
  correct?: boolean;
  /** A pontuação atribuída a esta resposta; só na resposta final. */
  score?: number;
  /** Capacidade estimada depois desta resposta; só na resposta final. */
  theta?: number;
  /** Erro padrão da estimativa de theta; só na resposta final. */
  sem?: number;
  /**
   * Nível CEFR apurado; **só na resposta final**. Com o teste a decorrer não
   * sai: o nível estimado a subir é a confirmação de que a resposta anterior
   * foi acertada (services/placement/placement_engine.py).
   */
  estimated_level?: CEFRLevel;
  /** A pergunta seguinte; null ou ausente quando o teste acabou. */
  next_question?: PlacementQuestion | null;
  /** O número da pergunta seguinte; ausente na resposta final. */
  question_number?: number;
  /** Limite inferior do intervalo de confiança do nível; só na resposta final. */
  ci_low?: CEFRLevel;
  /** Limite superior do mesmo intervalo; só na resposta final. */
  ci_high?: CEFRLevel;
  /** Respostas certas; só na resposta final. */
  correct_count?: number;
  /** Perguntas respondidas até agora; vem nas duas. */
  total_questions?: number;
  /** O registo das perguntas respondidas; só na resposta final. */
  log?: PlacementLogEntry[];
}

/**
 * Resposta de /api/placement/time-up/: o teste acabou pelo relógio.
 * `recorded` é false quando já não havia sessão para fechar (expirou, ou a
 * última resposta já tinha terminado o teste) — nesse caso não vem mais nada e
 * o ecrã fica com a estimativa que tinha.
 */
export interface PlacementTimeUpResponse {
  /** true quando o servidor deu o teste por terminado. */
  completed: boolean;
  /** true quando a tentativa ficou gravada; false quando já não havia sessão. */
  recorded: boolean;
  /** Capacidade estimada no fecho. */
  theta?: number;
  /** Erro padrão da estimativa de theta. */
  sem?: number;
  /** Nível CEFR com que o teste fechou. */
  estimated_level?: CEFRLevel;
  /** Limite inferior do intervalo de confiança do nível. */
  ci_low?: CEFRLevel;
  /** Limite superior do mesmo intervalo. */
  ci_high?: CEFRLevel;
  /** Respostas certas. */
  correct_count?: number;
  /** Perguntas respondidas. */
  total_questions?: number;
  /** O registo das perguntas respondidas. */
  log?: PlacementLogEntry[];
}

/* ─── LESSON ───────────────────────────────────────────────────────────────── */

/** O contexto que acompanha a conversa: de que lição, tema e nível se trata. */
export interface LessonContext {
  /** Título da unidade, mostrado no cabeçalho. */
  unitTitle: string;
  /** Tema da lição ou da conversa. */
  topic: string;
  /** Nível CEFR; aceita `string` para níveis que o browser não enumere. */
  cefr: CEFRLevel | string;
  /** A variante de inglês em curso. */
  variant: "UK" | "US";
  // Numa lição, o que GET /api/roadmap/unit/<id>/step/<step>/ devolve
  // ("engine", "objective" e os metadados da unidade); no free talk,
  // "topic_hint".
  [key: string]: unknown;
  // Dados do módulo do exame de nível (hooks/chat/exam/examMessages.ts,
  // buildExamLessonContext).
  examContext?: {
    /** O módulo em curso (listening, writing, ...). */
    module: string;
    /** O nível a que o exame pertence. */
    level: string;
    /** A variante de inglês do exame. */
    variant: string;
    // Só existem depois de POST /api/exam/start/; as mensagens antes do
    // primeiro módulo são mostradas sem sessão.
    session_id?: number;
    /** Os exercícios do módulo, pela ordem em que são mostrados. */
    exercises?: Array<{
      /** A posição do exercício no módulo, a contar de 1. */
      exercise_number: number;
      /** O tipo do exercício, que decide o componente que o desenha. */
      exercise_type: string;
      /** O enunciado. */
      instructions: string;
      /** O conteúdo do exercício; a forma depende do tipo. */
      content: Record<string, unknown>;
    }>;
  };
}

/* ─── ROUTING ──────────────────────────────────────────────────────────────── */

/** O estado que uma navegação leva para uma rota de chat. */
export interface ChatLocationState {
  /** Nome da lição, mostrado no cabeçalho. */
  lessonName?: string;
  /** Código da unidade (ex.: "B1_U1"). */
  unitId?: string;
  /** Identificador do step dentro da unidade. */
  stepId?: string;
  /** A variante de inglês em que a lição é servida. */
  variant?: "UK" | "US";
  /** true quando a rota abre o exame de nível. */
  examMode?: boolean;
  /** O nível da avaliação a abrir. */
  level?: CEFRLevel;
  // Revisão de uma lição concluída: o step só de leitura, com a conversa
  // gravada pelo motor das lições (useChatSession.ts deriva isReviewMode).
  reviewMode?: boolean;
  // Conversa livre aberta a partir do Practice sobre conteúdo já estudado: o
  // título do chat ganha o prefixo "Practice:".
  practiceMode?: boolean;
  // "Conversar sobre ela" a partir de uma palavra guardada (a Word of the Day
  // e o cartão *Guardados* do Practice) — string já pronta com o facto real (nunca
  // construída pelo backend), usada só para abrir a conversa de
  // free-talk sobre esse assunto específico (ver
  // build_free_talk_system_prompt no backend). Sem efeito fora de
  // free-talk.
  discussionTopic?: string;
  // Número da unidade dentro do nível (RoadmapUnit.order), enviado por
  // Lessons.tsx ao abrir o Progress Check. Usado nas mensagens do bot
  // ("Unit N — <título>"), em hooks/chat/progress_check/progressCheckMessages.ts.
  unitOrder?: number;
}

