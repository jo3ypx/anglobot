/**
 * src/hooks/chat/practice_bank/usePracticeBankLesson.ts
 *
 * Aula de exercícios de um cartão do Practice dentro do ChatInterface
 * (purpose "practice-bank", rota /practice/:skill/exercises[?exerciseId=N]).
 * O exercício e a correcção são do código, e o bot conduz a aula à volta deles
 * por POST /api/practice/bank/lesson-turn/.
 *
 * A aula abre com o bot a cumprimentar e a dizer o que vem a seguir, e só
 * começa quando o aluno carrega em "I'm ready" (como no placement, no exame e
 * no Progress Check): a página nunca abre com um exercício já no ecrã, sem
 * uma palavra antes. As falas da abertura saem do ecrã nesse clique — são a
 * apresentação, não a aula.
 *
 * A aula tem **um** exercício e acaba nele, em todos os tipos: não há
 * navegação para outro, e a página do skill é o caminho de volta.
 *
 * 1. GET /api/practice/bank/next/ (leva `exercise_id` quando vem de uma
 *    sugestão do "Suggested for you");
 * 2. fala de abertura (stage "open"); se o pedido falhar, a abertura é uma
 *    frase fixa do código e a aula segue;
 * 3. o exercício entra na conversa com a abertura por cima;
 * 4. o que o aluno escreve na caixa de mensagem vai para o exercício, com o
 *    histórico dele (stage "message"); se o pedido falhar, a mensagem volta
 *    para a caixa e aparece um aviso;
 * 5. quando o exercício fica feito — a correcção do código final, ou o fluxo
 *    próprio da escrita e da parte oral a terminar —, o bot fecha-o
 *    (stage "after_check") com os números da 1.ª correcção, uma só vez.
 *
 * É a fase "after_check" que grava a conclusão no servidor
 * (services/practice/practice_bank.py:practice_bank_lesson_turn), e por isso
 * a resposta dela decide o fim:
 * - com resposta, `finished` liga o botão de acabar, e é o aluno que abre o
 *   modal de conclusão (`completed`) depois de ler a correcção e a fala de
 *   fecho;
 * - sem ela nada ficou gravado: `closeFailed` liga o aviso, com `retryFinish`
 *   para repetir o pedido e a volta à página do skill como saída.
 *
 * Com `enabled` a false (os outros modos do ChatInterface), o hook não faz
 * nenhum pedido. Espera pelo perfil (`profileLoaded`) para saber a variante
 * activa da conta; sem ela, usa UK, como os cartões.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { useAuthFetch } from "../../auth/useAuthFetch";
import type { MessageType } from "../../../types";
import { dismissNotice, showNotice } from "../../../lib/noticeStore";
import {
  BANK_SKILLS,
  SUPPORTED_BANK_TYPES,
  type AreaFeedback,
  type BankExercise,
  type BankSkill,
} from "../../../lib/practiceBank";
import {
  PRACTICE_CARD_PATHS,
  PRACTICE_CARD_TITLES,
  clipLessonText,
  fallbackOpening,
  lessonHistory,
  practiceIntroMessages,
  validLessonScore,
  type LessonScore,
  type LessonStage,
  type PracticeLessonItem,
} from "../../../lib/practiceLesson";

/** Id do aviso de resposta falhada na NoticeRegion. */
const REPLY_FAILED_NOTICE = "practice-lesson-reply";

/** O que decide se a aula de exercícios arranca e em que variante. */
export interface PracticeBankLessonParams {
  /** true só com purpose "practice-bank". */
  enabled: boolean;
  /** O pedido do perfil terminou (useChatUserProfile). */
  profileLoaded: boolean;
  /** Variante activa da conta, ou null se o perfil não a trouxe. */
  activeVariant: "UK" | "US" | null;
}

/** O estado da aula de exercícios e os comandos da página. */
export interface PracticeBankLessonReturn {
  /** Skill do cartão, ou null se o URL não tem um skill válido. */
  skill: BankSkill | null;
  /** Chave de tradução do título do cabeçalho. */
  titleKey: string;
  /** A variante de inglês em que os exercícios são servidos. */
  variant: "UK" | "US";
  /** Os exercícios já abertos na aula, pela ordem em que apareceram. */
  items: PracticeLessonItem[];
  /** A pedir um exercício (e a abertura dele). */
  loading: boolean;
  /** O último pedido de exercício falhou. */
  failed: boolean;
  /** Não há exercício desbloqueado, ou o tipo não tem componente. */
  noneLeft: boolean;
  /** Chave do exercício a que a caixa de mensagem está presa (o último). */
  currentKey: string | null;
  /** A caixa de mensagem pode enviar. */
  canSend: boolean;
  /** Repete o pedido de exercício que falhou. */
  retry: () => void;
  /** Sai da aula e volta ao cartão do Practice. */
  backToCard: () => void;
  /** Envia a mensagem para o exercício actual; false se não foi entregue. */
  sendMessage: (text: string) => Promise<boolean>;
  /** A correcção de um exercício ficou final: o bot fecha-o (uma só vez). */
  finishExercise: (key: string, score: LessonScore | null, feedback?: AreaFeedback | null) => void;
  /**
   * O exercício ficou concluído no servidor e o bot já o fechou: falta o aluno
   * carregar no botão de acabar. null enquanto o exercício não está feito.
   */
  finished: { topic: string; score: LessonScore | null; feedback: AreaFeedback | null } | null;
  /**
   * O aluno acabou a aula e o modal de conclusão deve estar aberto; null
   * enquanto ele não carregou no botão.
   */
  completed: { topic: string; score: LessonScore | null; feedback: AreaFeedback | null } | null;
  /** Acaba a aula: fecha o exercício no ecrã e abre o modal de conclusão. */
  endExercise: () => void;
  /** O pedido que fecha e grava o exercício falhou; a aula não pode concluir-se. */
  closeFailed: boolean;
  /** Repete esse pedido. */
  retryFinish: () => void;
  /** Falas de abertura do bot, antes de haver exercício. */
  introMessages: string[];
  /** A aula ainda não começou: os botões de arranque estão à espera. */
  waitingToStart: boolean;
  /** O aluno carregou em "I'm ready": pede o primeiro exercício. */
  start: () => void;
}

/** Conduz a aula de exercícios do banco do Practice. */
export function usePracticeBankLesson({
  enabled,
  profileLoaded,
  activeVariant,
}: PracticeBankLessonParams): PracticeBankLessonReturn {
  const navigate = useNavigate();
  const authFetch = useAuthFetch();

  const { skill: skillParam } = useParams();
  const [searchParams] = useSearchParams();
  const skill = BANK_SKILLS.includes(skillParam as BankSkill) ? (skillParam as BankSkill) : null;
  const requestedId = Number(searchParams.get("exerciseId")) || null;
  const variant: "UK" | "US" = activeVariant ?? "UK";
  const variantRef = useRef(variant);
  useEffect(() => {
    variantRef.current = variant;
  });

  const [items, setItems] = useState<PracticeLessonItem[]>([]);
  // A aula não pede nada antes de o aluno dizer que está pronto.
  const [started, setStarted] = useState(false);
  const [loading, setLoading] = useState(false);
  const [failed, setFailed] = useState(false);
  const [noneLeft, setNoneLeft] = useState(false);
  // O exercício feito, pronto a fechar. Só é posto depois de o servidor
  // responder à fase "after_check", que é quem grava a conclusão. Ter valor
  // não abre o modal: abre o botão de acabar, que o aluno carrega depois de
  // ler a correcção e a fala de fecho do bot.
  const [finished, setFinished] = useState<
    { topic: string; score: LessonScore | null; feedback: AreaFeedback | null } | null
  >(null);
  // O mesmo exercício, já com o aluno a dizer que acabou: é isto que abre o
  // modal de fim.
  const [completed, setCompleted] = useState<
    { topic: string; score: LessonScore | null; feedback: AreaFeedback | null } | null
  >(null);
  // O pedido que fecha e grava o exercício não chegou ao servidor: o aluno vê
  // o aviso com a saída, em vez do botão de acabar.
  const [closeFailed, setCloseFailed] = useState(false);

  // Cópia síncrona dos itens: os pedidos lêem o histórico daqui, sem depender
  // de closures antigas, e cada actualização passa por commit().
  const itemsRef = useRef<PracticeLessonItem[]>([]);
  const commit = useCallback((next: PracticeLessonItem[]) => {
    itemsRef.current = next;
    setItems(next);
  }, []);
  const updateItem = useCallback(
    (key: string, change: (item: PracticeLessonItem) => PracticeLessonItem) => {
      commit(itemsRef.current.map((item) => (item.key === key ? change(item) : item)));
    },
    [commit],
  );

  const messageSeqRef = useRef(0);
  const nextMessageId = useCallback((key: string) => {
    messageSeqRef.current += 1;
    return `${key}-m${messageSeqRef.current}`;
  }, []);

  /**
   * Resposta completa do servidor a uma fase (a fala do bot e, numa mensagem
   * do aluno, o aviso de linguagem ofensiva ou a pista de voltar ao inglês);
   * null se o pedido falhou (rede ou HTTP).
   */
  const lessonTurnData = useCallback(
    async (payload: {
      exerciseId: number;
      stage: LessonStage;
      message?: string;
      history?: ReturnType<typeof lessonHistory>;
      score?: LessonScore | null;
    }): Promise<{ reply: string; moderation?: MessageType["notice"]; language_hint?: { english: string } } | null> => {
      try {
        const res = await authFetch("/api/practice/bank/lesson-turn/", {
          method: "POST",
          json: {
            exercise_id: payload.exerciseId,
            variant: variantRef.current,
            stage: payload.stage,
            message: payload.message ?? "",
            history: payload.history ?? [],
            score: payload.score ?? null,
          },
        });
        if (!res.ok) return null;
        const data = await res.json();
        return { ...data, reply: typeof data?.reply === "string" ? data.reply.trim() : "" };
      } catch {
        return null;
      }
    },
    [authFetch],
  );

  // Sem setState antes do primeiro await: quem pede outro exercício mostra o
  // indicador antes de chamar.
  const fetchExercise = useCallback(
    async (exerciseId: number | null) => {
      if (!skill) return;
      try {
        const params = new URLSearchParams({ skill, variant: variantRef.current });
        if (exerciseId) params.set("exercise_id", String(exerciseId));
        const res = await authFetch(`/api/practice/bank/next/?${params.toString()}`);
        if (!res.ok) throw new Error(String(res.status));
        const data = await res.json();
        const next = (data?.exercise ?? null) as BankExercise | null;
        setFailed(false);
        if (next && SUPPORTED_BANK_TYPES.has(next.exercise_type)) {
          // Fala de abertura; sem ela (pedido falhado ou resposta vazia), a
          // frase fixa do código, e a aula segue.
          const opening =
            (await lessonTurnData({ exerciseId: next.id, stage: "open" }))?.reply ||
            fallbackOpening(next, variantRef.current);
          const key = `${next.id}-${Date.now()}`;
          // Um exercício de cada vez: o anterior sai do ecrã.
          commit([
            {
              key,
              exercise: next,
              opening,
              messages: [],
              pending: 0,
              closed: false,
            },
          ]);
          setNoneLeft(false);
        } else {
          setNoneLeft(true);
        }
      } catch {
        setFailed(true);
      } finally {
        setLoading(false);
      }
    },
    [commit, lessonTurnData, skill, authFetch],
  );

  // Primeiro exercício, uma só vez: a ref sobrevive à montagem dupla do
  // StrictMode, e não há cancelamento, para o pedido da primeira montagem não
  // se perder. Só corre depois do "I'm ready".
  const startedRef = useRef(false);
  const start = useCallback(() => {
    if (!enabled || !profileLoaded || !skill || startedRef.current) return;
    startedRef.current = true;
    setStarted(true);
    setLoading(true);
    // Só o primeiro exercício usa o pedido da sugestão ("Suggested for you").
    void fetchExercise(requestedId);
  }, [enabled, profileLoaded, skill, fetchExercise, requestedId]);

  const retry = useCallback(() => {
    setLoading(true);
    void fetchExercise(itemsRef.current.length === 0 ? requestedId : null);
  }, [fetchExercise, requestedId]);

  const backToCard = useCallback(() => {
    navigate(skill ? PRACTICE_CARD_PATHS[skill] : "/dashboard/practice");
  }, [navigate, skill]);

  const current = items.length > 0 ? items[items.length - 1] : null;
  const canSend = enabled && !loading && current !== null && current.pending === 0;

  const sendMessage = useCallback(
    async (text: string): Promise<boolean> => {
      const item = itemsRef.current[itemsRef.current.length - 1];
      const message = clipLessonText(text.trim());
      if (!item || item.pending > 0 || !message) return false;

      const history = lessonHistory(item);
      const userMessageId = nextMessageId(item.key);
      updateItem(item.key, (it) => ({
        ...it,
        // A pergunta a meio do exercício vai para a conversa ao lado (aside).
        messages: [...it.messages, { id: userMessageId, text: message, sender: "user", aside: true }],
        pending: it.pending + 1,
      }));

      const data = await lessonTurnData({ exerciseId: item.exercise.id, stage: "message", message, history });
      if (data?.moderation) {
        // Mensagem ofensiva (decidido no servidor): o aviso, e os dois fora do histórico.
        dismissNotice(REPLY_FAILED_NOTICE);
        updateItem(item.key, (it) => ({
          ...it,
          messages: [
            ...it.messages.map((m) => (m.id === userMessageId ? { ...m, offRecord: true } : m)),
            { id: nextMessageId(item.key), text: "", sender: "ai", notice: data.moderation, offRecord: true, aside: true },
          ],
          pending: Math.max(0, it.pending - 1),
        }));
        return true;
      }
      const reply = data && data.reply ? data.reply : null;
      if (reply === null) {
        // A mensagem não foi respondida: sai da conversa e volta para a caixa.
        updateItem(item.key, (it) => ({
          ...it,
          messages: it.messages.filter((m) => m.id !== userMessageId),
          pending: Math.max(0, it.pending - 1),
        }));
        showNotice({ id: REPLY_FAILED_NOTICE, messageKey: "practiceLessonReplyFailed" });
        return false;
      }
      dismissNotice(REPLY_FAILED_NOTICE);
      const hint = data?.language_hint;
      updateItem(item.key, (it) => ({
        ...it,
        messages: [
          ...it.messages,
          { id: nextMessageId(item.key), text: reply, sender: "ai", aside: true },
          ...(hint && typeof hint.english === "string"
            ? [{ id: nextMessageId(item.key), text: "", sender: "ai" as const, hint: { english: hint.english }, offRecord: true, aside: true }]
            : []),
        ],
        pending: Math.max(0, it.pending - 1),
      }));
      return true;
    },
    [lessonTurnData, nextMessageId, updateItem],
  );

  // Argumentos do último fecho pedido, para o repetir quando o pedido falha.
  const closeArgsRef = useRef<{
    key: string;
    score: LessonScore | null;
    feedback: AreaFeedback | null;
  } | null>(null);

  const requestClose = useCallback(
    (key: string, score: LessonScore | null, feedback: AreaFeedback | null) => {
      const item = itemsRef.current.find((it) => it.key === key);
      if (!item) return;
      closeArgsRef.current = { key, score, feedback };
      setCloseFailed(false);
      const history = lessonHistory(item);
      const finalScore = validLessonScore(score);
      updateItem(key, (it) => ({ ...it, closed: true, pending: it.pending + 1 }));
      void lessonTurnData({
        exerciseId: item.exercise.id,
        stage: "after_check",
        history,
        score: finalScore,
      }).then((data) => {
        const reply = data?.reply ?? "";
        updateItem(key, (it) => ({
          ...it,
          messages: reply
            ? [...it.messages, { id: nextMessageId(key), text: reply, sender: "ai" }]
            : it.messages,
          pending: Math.max(0, it.pending - 1),
        }));
        // É este pedido que grava a conclusão (services/practice/practice_bank.py:
        // practice_bank_lesson_turn). Sem resposta dele o exercício não ficou
        // feito, e o aluno recebe a saída do aviso em vez do botão de acabar.
        if (!data) {
          setCloseFailed(true);
          return;
        }
        setFinished({
          topic: item.exercise.content.topic ?? "",
          score: finalScore,
          feedback,
        });
      });
    },
    [lessonTurnData, nextMessageId, updateItem],
  );

  const finishExercise = useCallback(
    (key: string, score: LessonScore | null, feedback?: AreaFeedback | null) => {
      const item = itemsRef.current.find((it) => it.key === key);
      if (!item || item.closed) return;
      requestClose(key, score, feedback ?? null);
    },
    [requestClose],
  );

  /** Repete o fecho que falhou, com a mesma pontuação e o mesmo juízo. */
  const retryFinish = useCallback(() => {
    const args = closeArgsRef.current;
    if (args) requestClose(args.key, args.score, args.feedback);
  }, [requestClose]);

  /**
   * O aluno carregou no botão de acabar: abre o modal de conclusão. O
   * exercício já está gravado desde a fase "after_check"; isto é só o fecho
   * do ecrã.
   */
  const endExercise = useCallback(() => setCompleted(finished), [finished]);

  return {
    skill,
    titleKey: skill ? PRACTICE_CARD_TITLES[skill] : "practiceExercisesButton",
    variant,
    items,
    loading,
    failed,
    noneLeft,
    currentKey: current?.key ?? null,
    canSend,
    retry,
    backToCard,
    sendMessage,
    finishExercise,
    finished,
    closeFailed,
    retryFinish,
    completed,
    endExercise,
    introMessages: skill ? practiceIntroMessages(skill, variant) : [],
    waitingToStart: enabled && profileLoaded && Boolean(skill) && !started,
    start,
  };
}
