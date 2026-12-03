/**
 * src/hooks/system/useConnection.ts
 *
 * O estado da ligação ao servidor (lib/connection.ts) para os componentes, mais
 * a sondagem que confirma que a ligação voltou.
 *
 * A sondagem existe porque o evento `online` do browser não prova nada: diz que
 * há interface de rede, não que o servidor responde. Quando ele dispara com a
 * app em baixo, faz-se **um** pedido ao `/api/feature-flags/` e é a resposta
 * dele que decide. Serve qualquer estado HTTP, incluindo o 401 de quem ainda
 * não tem sessão: o que se quer saber é se a resposta chega, e o
 * `apiFetch` trata de registar o resultado.
 *
 * Um pedido, e não uma série: enquanto a rede não voltar não há nada a ganhar
 * em insistir, e o evento `online` volta a disparar se ela voltar mais tarde.
 */
import { useCallback, useEffect, useSyncExternalStore } from "react";
import { apiFetch } from "../../lib/api";
import {
  getConnectionState,
  subscribeToConnection,
  watchBrowserConnection,
  type ConnectionState,
} from "../../lib/connection";

/** O endpoint da sondagem: resposta curta e sem efeitos. */
const PROBE_PATH = "/api/feature-flags/";

/** O estado da ligação e o que dele se precisa saber. */
export interface Connection {
  /** Em que estado está a ligação. */
  state: ConnectionState;
  /** Os pedidos não estão a chegar ao servidor. */
  offline: boolean;
}

/**
 * Lê o estado da ligação e mantém a sondagem ligada enquanto o componente
 * estiver montado.
 */
export function useConnection(): Connection {
  const state = useSyncExternalStore(subscribeToConnection, getConnectionState);

  const probe = useCallback(() => {
    // Sem estar em baixo não há nada a confirmar.
    if (getConnectionState() !== "offline") return;
    // O resultado não se lê: o apiFetch já escreveu o estado, e um erro aqui é
    // a própria falha de rede que se estava a confirmar.
    void apiFetch(PROBE_PATH).catch(() => {});
  }, []);

  useEffect(() => watchBrowserConnection(probe), [probe]);

  return { state, offline: state === "offline" };
}
