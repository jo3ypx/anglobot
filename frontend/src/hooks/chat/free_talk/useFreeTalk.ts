/**
 * src/hooks/chat/free_talk/useFreeTalk.ts
 *
 * Hook que gere as funcionalidades exclusivas do modo free-talk:
 * - Suggested replies (sugestões de resposta)
 * - Change topic (mudança de tópico com base nos interesses do utilizador)
 * - Conversation blocked: o servidor decide (services/moderation/strikes.py) e
 *   responde 403 "chat_blocked"; o pedido dispara CHAT_BLOCKED_EVENT
 *   (lib/chatModeration.ts) com a hora do fim do bloqueio, que fica em
 *   `blockedUntil` para o modal. A marca [CONVERSATION_BLOCKED] numa resposta
 *   do modelo (fluxo antigo) continua a contar.
 */

import { useState, useCallback, useEffect } from "react";
import { CHAT_BLOCKED_EVENT } from "../../../lib/chatModeration";
import { useAuthFetch } from "../../auth/useAuthFetch";
import type { LLMHistoryEntry } from "../../../types";

// Marcador de conversa bloqueada: o modelo escreve-o com parêntesis rectos ou
// normais, por isso a regex aceita as duas formas e ignora
// maiúsculas/minúsculas — igual à limpeza visual de chatMessageParsing.ts, para
// as duas não divergirem sobre o que conta como bloqueado.
const CONVERSATION_BLOCKED_REGEX = /[[(]CONVERSATION_BLOCKED[\])]/i;

// Os temas têm reserva (FALLBACK_TOPICS): um tema genérico serve para começar
// uma conversa qualquer. As sugestões de resposta não têm, nem aqui nem no
// servidor (services/chat/chat.py): uma resposta que serve para qualquer
// conversa não serve para nenhuma.
const FALLBACK_TOPICS = [
  "What is your favourite way to spend a weekend?",
  "If you could travel anywhere, where would you go and why?",
  "What is a skill you would like to learn this year?",
  "What kind of music do you enjoy listening to?",
];

/* ─── TYPES ────────────────────────────────────────────────────────────────── */

/** O estado dos dois painéis do free talk e o bloqueio da conversa. */
export interface UseFreeTalkReturn {
  /** As sugestões de resposta em mostra, no máximo três. */
  suggestions: string[];
  /** true enquanto as sugestões estão a ser pedidas. */
  suggestionsLoading: boolean;
  /** Os temas em mostra, no máximo quatro. */
  topics: string[];
  /** true enquanto os temas estão a ser pedidos. */
  topicsLoading: boolean;
  /** true com a tira das sugestões aberta. */
  showSuggestions: boolean;
  /** true com a tira dos temas aberta. */
  showTopics: boolean;
  /** true com a conversa bloqueada por moderação: não se envia nem se pede mais nada. */
  conversationBlocked: boolean;
  /** Hora (ISO) a que o bloqueio de 1 hora acaba, quando o servidor a deu. */
  blockedUntil: string | null;
  /** Pede as sugestões de resposta para a conversa até agora e abre a tira. */
  fetchSuggestions: (history: LLMHistoryEntry[]) => Promise<void>;
  /** Pede os temas ao servidor e abre a tira; com o pedido falhado, mostra os temas de reserva. */
  fetchTopics: () => Promise<void>;
  /** Abre a tira dos temas (pedindo-os) ou fecha-a se já estiver aberta. */
  toggleTopics: () => void;
  /** Fecha as duas tiras. */
  closePanels: () => void;
  /** Procura a marca de conversa bloqueada numa resposta do modelo e, se a encontrar, bloqueia. */
  checkBlocked: (response: string) => boolean;
  /** Esvazia as sugestões e fecha a tira. */
  clearSuggestions: () => void;
}

/* ─── HOOK ─────────────────────────────────────────────────────────────────── */

/**
 * @param topic tema da conversa quando o free talk foi aberto a partir de
 *   conteúdo guardado (palavra do dia, My Vocabulary, …): as sugestões de
 *   resposta ficam nesse tema.
 */
export function useFreeTalk(topic?: string): UseFreeTalkReturn {
  const authFetch = useAuthFetch();

  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [suggestionsLoading, setSuggestionsLoading] = useState(false);
  const [topics, setTopics] = useState<string[]>([]);
  const [topicsLoading, setTopicsLoading] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [showTopics, setShowTopics] = useState(false);
  const [conversationBlocked, setConversationBlocked] = useState(false);
  const [blockedUntil, setBlockedUntil] = useState<string | null>(null);

  // O servidor recusou uma mensagem (ou a abertura) por o free talk estar bloqueado.
  useEffect(() => {
    const onBlocked = (event: Event) => {
      const until = (event as CustomEvent<{ until: string | null }>).detail?.until ?? null;
      setBlockedUntil(until);
      setConversationBlocked(true);
      setShowSuggestions(false);
      setShowTopics(false);
    };
    window.addEventListener(CHAT_BLOCKED_EVENT, onBlocked);
    return () => window.removeEventListener(CHAT_BLOCKED_EVENT, onBlocked);
  }, []);

  /* ─── FETCH SUGGESTIONS ────────────────────────────────────────────────── */
  const fetchSuggestions = useCallback(
    async (history: LLMHistoryEntry[]): Promise<void> => {
      if (suggestionsLoading || conversationBlocked) return;

      setSuggestionsLoading(true);
      setShowTopics(false);

      try {
        const res = await authFetch(
          "/api/chat/free-talk/suggested-replies/",
          {
            method: "POST",
            json: topic ? { history, topic } : { history },
          },
        );

        if (!res.ok) throw new Error("Failed");

        const data = await res.json();
        const fetched: string[] = data.suggestions ?? [];
        setSuggestions(fetched.slice(0, 3));
        setShowSuggestions(true);
      } catch (err) {
        // O pedido falhou (rede, erro do servidor, JSON partido). Para o aluno
        // é o mesmo que o servidor devolver a lista vazia: a tira abre com a
        // linha a dizer que desta vez não há sugestões
        // (FreeTalkActions.tsx, suggestedRepliesNone). Regista-se a falha, sem
        // o histórico da conversa.
        console.error("useFreeTalk: falha ao pedir as sugestões de resposta", err);
        setSuggestions([]);
        setShowSuggestions(true);
      } finally {
        setSuggestionsLoading(false);
      }
    },
    [suggestionsLoading, conversationBlocked, authFetch, topic],
  );

  /* ─── FETCH TOPICS ─────────────────────────────────────────────────────── */
  const fetchTopics = useCallback(async (): Promise<void> => {
    if (topicsLoading || conversationBlocked) return;

    setTopicsLoading(true);
    setShowSuggestions(false);

    try {
      const res = await authFetch("/api/chat/free-talk/topics/");

      if (!res.ok) throw new Error("Failed");

      const data = await res.json();
      const fetched: string[] = data.topics ?? [];
      setTopics(fetched.slice(0, 4));
      setShowTopics(true);
    } catch {
      setTopics(FALLBACK_TOPICS);
      setShowTopics(true);
    } finally {
      setTopicsLoading(false);
    }
  }, [topicsLoading, conversationBlocked, authFetch]);

  /* ─── TOGGLE / CLOSE ───────────────────────────────────────────────────── */
  const toggleTopics = useCallback(() => {
    if (!showTopics) {
      fetchTopics();
    } else {
      setShowTopics(false);
    }
  }, [showTopics, fetchTopics]);

  const closePanels = useCallback(() => {
    setShowSuggestions(false);
    setShowTopics(false);
  }, []);

  const clearSuggestions = useCallback(() => {
    setSuggestions([]);
    setShowSuggestions(false);
  }, []);

  /* ─── CHECK BLOCKED ────────────────────────────────────────────────────── */
  const checkBlocked = useCallback((response: string): boolean => {
    const blocked = CONVERSATION_BLOCKED_REGEX.test(response);
    if (blocked) {
      setConversationBlocked(true);
      setShowSuggestions(false);
      setShowTopics(false);
    }
    return blocked;
  }, []);

  return {
    suggestions,
    suggestionsLoading,
    topics,
    topicsLoading,
    showSuggestions,
    showTopics,
    conversationBlocked,
    blockedUntil,
    fetchSuggestions,
    fetchTopics,
    toggleTopics,
    closePanels,
    checkBlocked,
    clearSuggestions,
  };
}
