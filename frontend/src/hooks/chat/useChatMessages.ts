/**
 * src/hooks/chat/useChatMessages.ts
 *
 * Mensagens do chat e envio ao backend (POST /api/chat/): histórico, texto
 * da caixa e estado de carregamento. O free talk envia as mensagens do aluno
 * (handleSend); o placement, o exame e o Progress Check pedem as mensagens de
 * abertura (callLLM). As lições não passam por aqui (motor das lições).
 */
import { useState, useCallback } from "react";
import { useAuthFetch } from "../auth/useAuthFetch";
import { CHAT_BLOCKED_ERROR, historyFor, reportChatBlock } from "../../lib/chatModeration";
import type { MessageType, LessonContext, LLMHistoryEntry } from "../../types";
import { formatLLMResponse, extractTextFromJSON } from "./chatMessageParsing";
import { translate } from "../../i18n/translate";

/* ─── TYPES ────────────────────────────────────────────────────────────────── */

/** O corpo de um pedido a POST /api/chat/ feito pelo `callLLM`. */
export interface CallLLMParams {
  /** O texto enviado ao modelo. */
  message: string;
  /** As falas anteriores; vazio quando o pedido abre a conversa. */
  history?: LLMHistoryEntry[];
  /** O modo da conversa, tal como o backend o espera no campo `mode`. */
  chatMode: string;
  /** Step a que a mensagem pertence; null fora das lições. */
  activeStepId: string | null;
  /** Contexto enviado no campo `lesson_context`. */
  lessonContext: LessonContext | null;
  /** Unidade a que a mensagem pertence; null fora das lições. */
  unitId: string | null;
  /** A variante de inglês em que o modelo responde. */
  variant: string;
}

/** O que o `handleSend` precisa de saber além do texto que está na caixa. */
export interface SendMessageParams {
  /** O modo da conversa, enviado no campo `mode`. */
  chatMode: string;
  /** Contexto enviado com a mensagem (no free talk, o topic_hint). */
  lessonContext: LessonContext | null;
  /** A variante de inglês em que o modelo responde. */
  variant: string;
}

/** A conversa e as acções que a alteram. */
export interface ChatMessagesReturn {
  /** A conversa, pela ordem em que é desenhada. */
  messages: MessageType[];
  /** Escreve a conversa; usado pelos hooks dos outros modos para juntarem as suas mensagens. */
  setMessages: React.Dispatch<React.SetStateAction<MessageType[]>>;
  /** O texto que está na caixa de escrita. */
  inputText: string;
  /** Escreve o texto da caixa. */
  setInputText: (text: string) => void;
  /** true enquanto se espera uma resposta; a caixa não deixa enviar outra. */
  isLoading: boolean;
  /** Escreve o estado de espera. */
  setIsLoading: (loading: boolean) => void;
  /** Faz um pedido ao /api/chat/ e devolve a resposta formatada, sem tocar na conversa. */
  callLLM: (params: CallLLMParams) => Promise<string>;
  /** Envia o texto da caixa e junta à conversa a mensagem do aluno e a resposta. */
  handleSend: (params: SendMessageParams) => Promise<void>;
}

/* ─── HOOK ─────────────────────────────────────────────────────────────────── */

/**
 * Guarda a conversa e fala com o /api/chat/.
 */
export function useChatMessages(): ChatMessagesReturn {
  const authFetch = useAuthFetch();

  const [messages, setMessages] = useState<MessageType[]>([]);
  const [inputText, setInputText] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  /* ─── callLLM ──────────────────────────────────────────────────────────── */
  /**
   * Pede uma resposta ao /api/chat/ e devolve-a formatada. Quem chama decide o
   * que fazer com ela; a conversa não é tocada aqui. Um bloqueio do free talk é
   * comunicado ao aluno pelo `reportChatBlock` e o erro é propagado.
   */
  const callLLM = useCallback(
    async ({
      message,
      history = [],
      chatMode,
      activeStepId,
      lessonContext,
      unitId,
      variant,
    }: CallLLMParams): Promise<string> => {
      const res = await authFetch("/api/chat/", {
        method: "POST",
        json: {
          message,
          history,
          mode: chatMode,
          step_id: activeStepId,
          lesson_context: lessonContext,
          unit_id: unitId,
          variant,
        },
      });
      if (!res.ok) {
        const blocked = await reportChatBlock(res);
        const error = new Error("LLM request failed");
        if (blocked) error.name = CHAT_BLOCKED_ERROR;
        throw error;
      }
      const data = await res.json();
      return formatLLMResponse(extractTextFromJSON(data));
    },
    [authFetch],
  );

  /* ─── handleSend ───────────────────────────────────────────────────────── */
  /** Envia a mensagem da caixa (free talk) e junta a resposta do bot. */
  const handleSend = useCallback(
    async ({ chatMode, lessonContext, variant }: SendMessageParams): Promise<void> => {
      const messageText = inputText;
      if (!messageText.trim() || isLoading) return;

      const userMsg: MessageType = {
        id: Date.now(),
        text: messageText,
        sender: "user",
      };
      const newHistory = [...messages, userMsg];
      setMessages(newHistory);
      setInputText("");
      setIsLoading(true);

      try {
        const res = await authFetch("/api/chat/", {
          method: "POST",
          json: {
            message: messageText,
            history: historyFor(newHistory),
            mode: chatMode,
            step_id: null,
            lesson_context: lessonContext ?? {},
            unit_id: null,
            variant,
          },
        });

        if (await reportChatBlock(res)) {
          // Free talk bloqueado: a mensagem não entra na conversa (o modal tapa o chat).
          setMessages((prev) => prev.filter((m) => m.id !== userMsg.id));
          return;
        }
        // Qualquer outro estado de erro (incluindo o 502 de o modelo não ter
        // respondido) cai no catch, que põe o aviso da interface na conversa,
        // fora do histórico. O corpo de um erro não é uma fala do bot.
        if (!res.ok) throw new Error(`chat ${res.status}`);
        const data = await res.json();

        // Mensagem ofensiva (decidido no servidor): não foi ao modelo. O aviso
        // aparece na língua da interface e os dois ficam fora do histórico.
        if (data?.status === "moderation" && data?.moderation) {
          setMessages((prev) => [
            ...prev.map((m) => (m.id === userMsg.id ? { ...m, offRecord: true } : m)),
            { id: Date.now() + 1, text: "", sender: "ai", notice: data.moderation, offRecord: true },
          ]);
          return;
        }
        const rawResponse = extractTextFromJSON(data);
        const hint =
          data?.language_hint && typeof data.language_hint.english === "string"
            ? { id: Date.now() + 3, text: "", sender: "ai" as const, hint: { english: data.language_hint.english }, offRecord: true }
            : null;

        setMessages((prev) => [
          ...prev,
          {
            id: Date.now() + 1,
            text: formatLLMResponse(rawResponse),
            sender: "ai",
          },
          ...(hint ? [hint] : []),
        ]);
      } catch {
        // Aviso da interface, não uma fala do bot: fica na língua activa e
        // fora do histórico enviado ao modelo (`offRecord`).
        setMessages((prev) => [
          ...prev,
          {
            id: Date.now() + 2,
            text: translate("chatSendFailed"),
            sender: "ai",
            offRecord: true,
          },
        ]);
      } finally {
        setIsLoading(false);
      }
    },
    [authFetch, inputText, isLoading, messages],
  );

  return {
    messages,
    setMessages,
    inputText,
    setInputText,
    isLoading,
    setIsLoading,
    callLLM,
    handleSend,
  };
}
