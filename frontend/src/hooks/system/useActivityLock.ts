/**
 * src/hooks/system/useActivityLock.ts
 *
 * O ferrolho de actividade visto de um ecrã: pergunta se pode entrar, segura-o
 * enquanto a actividade estiver aberta e larga-o à saída.
 *
 * Junta as duas metades. A do browser (lib/activityLock.ts) responde sem rede e
 * trava dois separadores do mesmo computador no mesmo instante; a da conta
 * (`/api/activity/claim/`) trava a mesma conta em dispositivos diferentes, que
 * é o que o ferrolho do browser não vê. As duas têm a mesma validade de 15
 * segundos, para expirarem juntas.
 *
 * **Quem chega primeiro fica, e não há tomada de posse.** O segundo é barrado e
 * fica a saber que actividade está aberta, para o ecrã lho dizer. A saída é
 * voltar ao sítio onde começou, ou esperar que o batimento de lá pare.
 *
 * **Só uma recusa explícita barra.** Uma falha de rede, um estado HTTP de erro
 * ou um corpo sem o campo `held` deixam entrar: quem decide é o servidor, e uma
 * resposta que não se percebe não pode fechar a um aluno uma actividade que
 * ninguém está a fazer. É a mesma regra do portão da moderação
 * (hooks/chat/useChatBlockGate.ts). O ferrolho do browser continua a valer, e é
 * ele que apanha o caso dos dois separadores, que é o mais comum.
 *
 * O `activity` é constante durante a vida do componente — vem de um literal na
 * rota, ou é `null` nos cartões, que só usam o `checkBeforeEntering`. É o que
 * permite ler o ferrolho do browser uma vez, no render, em vez de o pôr num
 * efeito: a decisão local é síncrona e não precisa de uma passagem pelo estado.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { useAuthFetch } from "../auth/useAuthFetch";
import {
  activityOpenElsewhere,
  holdActivity,
  tabId,
  HEARTBEAT_MS,
  type ActivityKind,
} from "../../lib/activityLock";

/** O estado do ferrolho e o que fazer com ele. */
export interface ActivityLock {
  /** A actividade que está aberta noutro lado; null quando não há conflito. */
  busyWith: ActivityKind | null;
  /** Já se sabe se pode entrar (a pergunta ao servidor terminou). */
  decided: boolean;
  /**
   * Pergunta se pode entrar nesta actividade, sem a abrir. Para os cartões,
   * antes de navegarem. Com false, `busyWith` já tem a actividade aberta.
   */
  checkBeforeEntering: (activity: ActivityKind) => Promise<boolean>;
  /** Fecha o aviso. */
  dismiss: () => void;
}

/** Pergunta ao servidor e segura o ferrolho enquanto `activity` não for null. */
export function useActivityLock(activity: ActivityKind | null): ActivityLock {
  const authFetch = useAuthFetch();
  // Escrito só de dentro de callbacks. Nunca do corpo de um efeito, que
  // encadeia renders (react-hooks/set-state-in-effect).
  const [remoteBusy, setRemoteBusy] = useState<ActivityKind | null>(null);
  const [remoteDecided, setRemoteDecided] = useState(false);
  const alive = useRef(true);

  // A decisão local, tirada uma vez no primeiro render pelo inicializador
  // preguiçoso do useState: é uma leitura síncrona do localStorage, e fixá-la
  // impede o ecrã de mudar de resposta a meio. Um `useRef` servia o mesmo fim
  // mas lia-se durante o render, que é o que o react-hooks/refs proíbe — e com
  // razão, porque um valor lido assim não acorda o componente quando muda.
  const [localBusy] = useState<ActivityKind | null>(
    () => (activity ? activityOpenElsewhere() : null),
  );

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  /**
   * Pede o ferrolho da conta ao servidor.
   *
   * @returns A actividade aberta noutro sítio quando o servidor recusa com
   * `held` falso; null em qualquer outro caso, incluindo o pedido falhado e a
   * resposta que não traz o campo — nenhum deles barra.
   */
  const claim = useCallback(
    async (kind: ActivityKind): Promise<ActivityKind | null> => {
      try {
        const res = await authFetch("/api/activity/claim/", {
          method: "POST",
          json: { activity: kind, holder: tabId() },
        });
        if (!res.ok) return null;
        const data = await res.json();
        if (data?.held === false) return (data?.activity as ActivityKind) ?? kind;
        return null;
      } catch {
        return null;
      }
    },
    [authFetch],
  );

  const checkBeforeEntering = useCallback(
    async (kind: ActivityKind): Promise<boolean> => {
      // O browser primeiro: responde sem rede e apanha o caso dos dois
      // separadores sem gastar uma ida ao servidor.
      const local = activityOpenElsewhere();
      if (local) {
        if (alive.current) setRemoteBusy(local);
        return false;
      }
      const remote = await claim(kind);
      if (remote && alive.current) setRemoteBusy(remote);
      return remote === null;
    },
    [claim],
  );

  // Enquanto a actividade está aberta neste ecrã: segurar as duas metades.
  useEffect(() => {
    if (!activity || localBusy) return;

    // A marca do browser é escrita já: o separador do lado tem de a ver no
    // instante seguinte, e não depois da resposta do servidor.
    const releaseLocal = holdActivity(activity);
    let releaseRemote = () => {};

    void (async () => {
      const remote = await claim(activity);
      if (!alive.current) return;
      if (remote) {
        // A conta tem a actividade aberta noutro dispositivo: larga-se a marca
        // local, que foi escrita à frente da resposta.
        releaseLocal();
        setRemoteBusy(remote);
        setRemoteDecided(true);
        return;
      }
      setRemoteDecided(true);

      const timer = setInterval(() => {
        void authFetch("/api/activity/heartbeat/", {
          method: "POST",
          json: { holder: tabId() },
        }).catch(() => {});
      }, HEARTBEAT_MS);
      releaseRemote = () => {
        clearInterval(timer);
        void authFetch("/api/activity/release/", {
          method: "POST",
          json: { holder: tabId() },
        }).catch(() => {});
      };
    })();

    return () => {
      releaseLocal();
      releaseRemote();
    };
  }, [activity, localBusy, claim, authFetch]);

  return {
    // O conflito local vem do render e não do estado; o remoto vem das
    // respostas do servidor e dos cartões.
    busyWith: localBusy ?? remoteBusy,
    // Sem actividade a segurar não há nada a esperar, e um conflito local já é
    // decisão: nos dois casos a porta pode desenhar-se já.
    decided: !activity || localBusy !== null || remoteDecided,
    checkBeforeEntering,
    dismiss: () => setRemoteBusy(null),
  };
}
