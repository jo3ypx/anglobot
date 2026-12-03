/**
 * src/hooks/chat/free_talk/useFreeTalkConversation.ts
 *
 * Ligação do free talk ao resto do chat: verifica cada resposta do bot,
 * abre o modal de saída quando a conversa fica bloqueada e trata as
 * escolhas nos painéis de sugestões e de tópicos.
 */
import { useCallback, useEffect } from "react";
import type { LLMHistoryEntry, MessageType } from "../../../types";
import { historyFor } from "../../../lib/chatModeration";

/** O que o free talk precisa do resto do chat para se ligar a ele. */
interface UseFreeTalkConversationParams {
  /** true na rota do free talk; fora dela, o hook não faz nada. */
  isFreeTalkMode: boolean;
  /** A conversa; a última mensagem do bot é a que se examina. */
  messages: MessageType[];
  /** Escreve o texto da caixa, onde a sugestão ou o pedido de tema é colocado. */
  setInputText: (text: string) => void;
  /** Valores e acções do `useFreeTalk`. */
  /** true com a tira das sugestões aberta. */
  showSuggestions: boolean;
  /** Pede as sugestões de resposta para a conversa até agora. */
  fetchSuggestions: (history: LLMHistoryEntry[]) => Promise<void>;
  /** Fecha as tiras das sugestões e dos temas. */
  closePanels: () => void;
  /** Procura a marca de conversa bloqueada numa resposta do modelo. */
  checkBlocked: (response: string) => boolean;
  /** Esvazia as sugestões e fecha a tira. */
  clearSuggestions: () => void;
  /** Abre o modal de saída do chat (do `useExitModal`). */
}

/** O que os botões das duas tiras chamam. */
interface UseFreeTalkConversationReturn {
  /** Copia a sugestão escolhida para a caixa de texto e esconde as sugestões. */
  handleSuggestionSelect: (text: string) => void;
  /** Fecha os painéis e escreve na caixa de texto o pedido para mudar de tópico. */
  handleTopicSelect: (topic: string) => void;
  /** Fecha as sugestões se estiverem abertas; senão, pede-as com o histórico actual. */
  handleSuggestionsClick: () => void;
}

/**
 * Vigia as respostas do bot e trata as escolhas feitas nas tiras das
 * sugestões e dos temas.
 */
export function useFreeTalkConversation({
  isFreeTalkMode,
  messages,
  setInputText,
  showSuggestions,
  fetchSuggestions,
  closePanels,
  checkBlocked,
  clearSuggestions,
}: UseFreeTalkConversationParams): UseFreeTalkConversationReturn {
  // A cada resposta nova do bot: procura a marca de bloqueio e fecha os painéis.
  useEffect(() => {
    if (!isFreeTalkMode || messages.length === 0) return;
    const lastMsg = messages[messages.length - 1];
    if (lastMsg.sender === "ai") {
      checkBlocked(lastMsg.text);
      closePanels();
    }
  }, [messages, isFreeTalkMode, checkBlocked, closePanels]);

  const handleSuggestionSelect = useCallback(
    (text: string) => {
      setInputText(text);
      clearSuggestions();
    },
    [setInputText, clearSuggestions],
  );

  const handleTopicSelect = useCallback(
    (topic: string) => {
      closePanels();
      setInputText(`Let's talk about: ${topic}`);
    },
    [closePanels, setInputText],
  );

  const handleSuggestionsClick = useCallback(() => {
    if (showSuggestions) {
      closePanels();
      return;
    }
    fetchSuggestions(historyFor(messages));
  }, [showSuggestions, messages, fetchSuggestions, closePanels]);

  return { handleSuggestionSelect, handleTopicSelect, handleSuggestionsClick };
}
