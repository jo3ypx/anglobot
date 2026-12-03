/**
 * src/lib/chatModeration.ts
 *
 * Ligação do browser à moderação do servidor (services/moderation/):
 * - `historyFor`: o histórico enviado ao modelo, sem as mensagens ofensivas, os
 *   avisos nem as pistas (`offRecord`);
 * - `CHAT_BLOCKED_EVENT`: o servidor respondeu 403 "chat_blocked" (3.ª ofensa,
 *   ou o bloqueio de 1 hora ainda a correr); quem fez o pedido dispara o
 *   evento com a hora do fim e o free talk (useFreeTalk) mostra o modal do
 *   bloqueio. O bloqueio é da conta e fecha todas as conversas; a entrada é
 *   barrada antes disso (hooks/chat/useChatBlockGate.ts).
 */
import type { LLMHistoryEntry, MessageType } from "../types";

/**
 * `name` do erro atirado quando o pedido falhou por bloqueio da conta. Quem
 * apanha o erro distingue-o assim de uma falha de rede ou do modelo, e não
 * põe no lugar da conversa uma saudação de recurso.
 */
export const CHAT_BLOCKED_ERROR = "ChatBlockedError";

/** Nome do evento disparado em `window` quando o servidor bloqueia as conversas. */
export const CHAT_BLOCKED_EVENT = "anglobot:chat-blocked";

/**
 * Converte as mensagens do ecrã no histórico que vai para o modelo: deixa de
 * fora as marcadas `offRecord` e os avisos (`notice`), e traduz o remetente
 * para os papéis que o modelo conhece.
 */
export function historyFor(messages: MessageType[]): LLMHistoryEntry[] {
  return messages
    .filter((message) => !message.offRecord && !message.notice)
    .map((message) => ({
      role: message.sender === "ai" ? "assistant" : "user",
      content: message.text,
    }));
}

/**
 * Se a resposta é o 403 do bloqueio das conversas, avisa (evento com a hora do
 * fim) e devolve true.
 */
export async function reportChatBlock(res: Response): Promise<boolean> {
  if (res.status !== 403) return false;
  try {
    const data = await res.clone().json();
    if (data?.code !== "chat_blocked") return false;
    window.dispatchEvent(
      new CustomEvent(CHAT_BLOCKED_EVENT, { detail: { until: data?.extra?.blocked_until ?? null } }),
    );
    return true;
  } catch {
    return false;
  }
}
