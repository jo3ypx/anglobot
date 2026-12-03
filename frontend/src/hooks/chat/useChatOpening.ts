/**
 * src/hooks/chat/useChatOpening.ts
 *
 * Abertura das conversas que começam com mensagens do bot no chat:
 *   - placement: três mensagens fixas e onAssessmentReady (os botões de
 *     pronto);
 *   - free talk: uma saudação gerada pelo modelo; aberto a partir de conteúdo
 *     guardado (topic_hint), a saudação já entra no tema.
 * Os outros modos abrem noutro sítio: as lições no motor das lições
 * (useScriptLesson), o exame em useExamFlow, o Progress Check em
 * useProgressCheckFlow e a aula de exercícios do Practice em
 * usePracticeBankLesson.
 */
import { useEffect, useRef } from "react";
import type { MessageType, LessonContext } from "../../types";
import { CHAT_BLOCKED_ERROR } from "../../lib/chatModeration";
import type { CallLLMParams } from "./useChatMessages";

/** O que a abertura precisa para saber qual gerar e onde a pôr. */
export interface ChatOpeningParams {
  /** true no teste de nivelamento: abre com as três mensagens fixas. */
  isAssessmentMode: boolean;
  /** true na conversa livre: abre com uma saudação gerada pelo modelo. */
  isFreeTalkMode: boolean;
  /** Contexto da conversa; o `topic_hint` faz a saudação entrar no tema. */
  lessonContext: LessonContext | null;
  /** O modo da conversa, enviado no campo `mode` do pedido da saudação. */
  chatMode: string;
  /** A variante de inglês em que o modelo responde. */
  variant: string;
  /** Escreve a conversa, onde as mensagens de abertura entram. */
  setMessages: React.Dispatch<React.SetStateAction<MessageType[]>>;
  /** Liga e desliga o indicador de escrita entre as mensagens de abertura. */
  setIsLoading: (loading: boolean) => void;
  /** Pede a saudação do free talk ao /api/chat/. */
  callLLM: (params: CallLLMParams) => Promise<string>;
  /** Chamado no fim da abertura do placement, para mostrar os botões de pronto. */
  onAssessmentReady?: () => void;
  /**
   * Número que, ao mudar, faz a abertura ser gerada outra vez. Serve o
   * recomeço do teste de nivelamento depois de um cancelamento, que repõe a
   * conversa da explicação sem sair da rota (hooks/onboarding/usePlacementFlow.ts).
   * Sem ele a abertura acontece uma só vez por montagem.
   */
  replayToken?: number;
}

/**
 * Gera a abertura da conversa uma única vez por sessão, nos modos que abrem
 * com mensagens do bot.
 */
export function useChatOpening({
  isAssessmentMode,
  isFreeTalkMode,
  lessonContext,
  chatMode,
  variant,
  setMessages,
  setIsLoading,
  callLLM,
  onAssessmentReady,
  replayToken = 0,
}: ChatOpeningParams): void {
  /** Impede a abertura de ser gerada mais do que uma vez. */
  const hasInitialized = useRef(false);
  /** Último `replayToken` visto, para distinguir um pedido novo de um render. */
  const lastReplayToken = useRef(replayToken);

  useEffect(() => {
    if (lastReplayToken.current !== replayToken) {
      lastReplayToken.current = replayToken;
      hasInitialized.current = false;
    }
    if (hasInitialized.current) return;
    if (!isAssessmentMode && !isFreeTalkMode) return;

    const generate = async () => {
      setIsLoading(true);

      try {
        if (isAssessmentMode) {
          setMessages([
            {
              id: Date.now(),
              text: "Hi! I'm AngloBot, your English learning assistant.",
              sender: "ai",
            },
          ]);
          setIsLoading(false);

          await new Promise((r) => setTimeout(r, 700));
          setIsLoading(true);
          await new Promise((r) => setTimeout(r, 900));
          setMessages((prev) => [
            ...prev,
            {
              id: Date.now() + 1,
              text: "Before preparing your lessons, I'll do a short level check. It is brief, adaptive, and helps me place you at the right CEFR level.",
              sender: "ai",
            },
          ]);
          setIsLoading(false);

          await new Promise((r) => setTimeout(r, 700));
          setIsLoading(true);
          await new Promise((r) => setTimeout(r, 900));
          setMessages((prev) => [
            ...prev,
            {
              id: Date.now() + 2,
              text: "Are you ready to begin the test?",
              sender: "ai",
            },
          ]);
          setIsLoading(false);
          await new Promise((r) => setTimeout(r, 300));
          onAssessmentReady?.();
        } else {
          // Free talk aberto a partir de conteúdo guardado (palavra do dia, …):
          // a abertura já entra no tema — um modelo de 8B segue o pedido da
          // mensagem e ignora a instrução do prompt de sistema.
          const topic = lessonContext?.topic_hint;
          const trigger = topic
            ? "Greet the student in ONE short sentence, then start the conversation about this topic " +
              `with ONE simple, friendly question about it: ${topic}\n` +
              "Use only the information given; do not add facts. Speak strictly in English. 3 sentences max."
            : `Generate a warm welcome greeting (2 sentences max). Speak strictly in English.`;
          const text = await callLLM({
            message: trigger,
            history: [],
            chatMode,
            activeStepId: null,
            lessonContext,
            unitId: null,
            variant,
          });
          setMessages([{ id: Date.now(), text, sender: "ai" }]);
          setIsLoading(false);
        }
      } catch (err) {
        // A falha fica registada na consola; o aluno recebe uma saudação fixa.
        //
        // Menos num caso: o 403 do bloqueio da conta. A saudação de recurso
        // punha o aluno dentro de uma conversa em que não pode escrever, e era
        // por aqui que ele entrava depois de a porta o ter barrado
        // (hooks/chat/useChatBlockGate.ts). O `reportChatBlock` do `callLLM`
        // já disparou o aviso; aqui a conversa fica vazia.
        console.error("useChatOpening: falha ao gerar a abertura", err);
        setIsLoading(false);
        if (err instanceof Error && err.name === CHAT_BLOCKED_ERROR) return;
        setMessages([
          {
            id: Date.now(),
            text: "Hello! I'm AngloBot. How can I help you practise English today?",
            sender: "ai",
          },
        ]);
      }
    };

    // O guard só é marcado quando o temporizador dispara. Em StrictMode o
    // React monta, desmonta e volta a montar o componente em desenvolvimento:
    // a primeira invocação é cancelada pelo cleanup antes de marcar o guard,
    // e a segunda consegue agendar e gerar a abertura.
    let cancelled = false;
    const timerId = setTimeout(() => {
      if (cancelled) return;
      hasInitialized.current = true;
      void generate();
    }, 50);
    return () => {
      cancelled = true;
      clearTimeout(timerId);
    };
  }, [
    isAssessmentMode,
    isFreeTalkMode,
    lessonContext,
    chatMode,
    variant,
    callLLM,
    onAssessmentReady,
    setIsLoading,
    setMessages,
    replayToken,
  ]);
}
