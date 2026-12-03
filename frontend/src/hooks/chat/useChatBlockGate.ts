/**
 * src/hooks/chat/useChatBlockGate.ts
 *
 * A porta das conversas: diz se a conta está bloqueada antes de se entrar numa,
 * para os cartões que abrem um chat barrarem em vez de deixarem o aluno lá
 * chegar.
 *
 * O bloqueio é por conta, dura uma hora e fecha **todas** as conversas — os
 * steps do roadmap, os exercícios do Practice, o free talk, o Progress Check e
 * o exame de nível (services/moderation/strikes.py) —, onde quer que tenha
 * sido ganho: as ofensas contam nas três primeiras, que são as que passam
 * texto do aluno ao modelo, e as duas avaliações só verificam o bloqueio.
 *
 * O servidor recusa-as todas (403 chat_blocked), mas só quando o pedido é
 * feito: pelo caminho da abertura, a falha dava a saudação fixa do
 * `useChatOpening` e o aluno entrava na conversa na mesma, a descobrir que não
 * podia escrever só quando escrevia.
 *
 * A leitura é feita uma vez à montagem (GET /api/chat/block-status/) e
 * outra a cada tentativa de entrar: uma página do dashboard fica aberta muito
 * tempo, e um bloqueio começado entretanto não pode passar.
 *
 * Um pedido que falhe não barra nada: a decisão é do servidor, que continua a
 * recusar as mensagens, e uma falha de rede não pode fechar a conversa a quem
 * não fez nada.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { useAuthFetch } from "../auth/useAuthFetch";

/** Estado do bloqueio e o que fazer com ele. */
export interface ChatBlockGate {
  /** Instante em que o bloqueio acaba, em ISO; null quando não há bloqueio. */
  blockedUntil: string | null;
  /** Há um bloqueio a correr. */
  blocked: boolean;
  /**
   * Confirma o estado com o servidor e devolve true quando pode entrar. Com
   * false, `blockedUntil` já tem a hora do fim para o aviso.
   */
  checkBeforeEntering: () => Promise<boolean>;
  /** Fecha o aviso. */
  dismiss: () => void;
}

/**
 * Lê o estado do bloqueio do free talk da conta.
 *
 * @param enabled Com false, não lê nada (a página não abre conversas).
 */
export function useChatBlockGate(enabled = true): ChatBlockGate {
  const authFetch = useAuthFetch();
  const [blockedUntil, setBlockedUntil] = useState<string | null>(null);
  const [showing, setShowing] = useState(false);
  const alive = useRef(true);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  /** O estado do servidor; null quando o pedido falha (não decide nada). */
  const read = useCallback(async (): Promise<string | null | undefined> => {
    try {
      const res = await authFetch("/api/chat/block-status/");
      if (!res.ok) return undefined;
      const data = await res.json();
      return typeof data?.blocked_until === "string" ? data.blocked_until : null;
    } catch {
      return undefined;
    }
  }, [authFetch]);

  // Leitura de abertura: com ela, o cartão pode mostrar-se já barrado em vez
  // de só reagir ao clique.
  useEffect(() => {
    if (!enabled) return;
    void (async () => {
      const until = await read();
      if (alive.current && until !== undefined) setBlockedUntil(until);
    })();
  }, [enabled, read]);

  const checkBeforeEntering = useCallback(async () => {
    const until = await read();
    // Pedido falhado: segue. Quem decide é o servidor, e ele recusa as
    // mensagens de qualquer maneira.
    if (until === undefined) return true;
    if (alive.current) {
      setBlockedUntil(until);
      setShowing(until !== null);
    }
    return until === null;
  }, [read]);

  return {
    blockedUntil,
    blocked: showing,
    checkBeforeEntering,
    dismiss: () => setShowing(false),
  };
}
