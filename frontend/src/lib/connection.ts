/**
 * src/lib/connection.ts
 *
 * O estado da ligação ao servidor, partilhado por toda a app.
 *
 * A fonte de verdade é o que acontece aos pedidos reais, e não o
 * `navigator.onLine`: o `onLine` diz se há interface de rede ligada, não se o
 * servidor responde, e dá verdadeiro com o Wi-Fi ligado a um router sem
 * internet. Por isso só o usamos num sentido — `false` é prova de que não há
 * rede, `true` não prova nada.
 *
 * A regra que decide tudo: **uma resposta que chega prova que a rede está de
 * pé, seja qual for o estado HTTP.** Um 401, um 403 ou um 500 vieram do
 * servidor, logo houve ligação. Só um `fetch` que rejeita é falha de rede.
 *
 * Nada é reenviado daqui. Reenviar sozinho cria pedidos repetidos e, num
 * `check-username` ou num envio de resposta, duplicados do lado do servidor;
 * quem repete é o aluno, no botão que volta a ficar activo.
 */

/** Em que estado está a ligação ao servidor. */
export type ConnectionState =
  /** Os pedidos chegam ao servidor. */
  | "online"
  /** O último pedido não chegou ao servidor. */
  | "offline"
  /** Esteve em baixo e voltou; mostra-se por instantes e passa a `online`. */
  | "recovered";

/** Quanto tempo o aviso de ligação reposta fica à vista. */
export const RECOVERED_MS = 4_000;

let state: ConnectionState = "online";
const listeners = new Set<() => void>();
let recoveredTimer: ReturnType<typeof setTimeout> | null = null;

/** Avisa quem está à escuta de que o estado mudou. */
function emit(): void {
  for (const listener of listeners) listener();
}

/** Escreve o estado novo e avisa, se for diferente do que lá estava. */
function set(next: ConnectionState): void {
  if (state === next) return;
  state = next;
  emit();
}

/** O estado actual, para o `useSyncExternalStore` e para quem lê sem React. */
export function getConnectionState(): ConnectionState {
  return state;
}

/**
 * Fica à escuta das mudanças de estado.
 *
 * @returns Função que desliga a escuta.
 */
export function subscribeToConnection(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/** Um pedido não chegou ao servidor. */
export function reportNetworkFailure(): void {
  if (recoveredTimer) {
    clearTimeout(recoveredTimer);
    recoveredTimer = null;
  }
  set("offline");
}

/**
 * Chegou uma resposta do servidor, seja qual for o estado HTTP.
 *
 * Vindo de uma falha, passa por `recovered` para o aviso poder dizer que a
 * ligação voltou; de `online` não faz nada.
 */
export function reportNetworkSuccess(): void {
  if (state === "online") return;
  if (state === "offline") {
    set("recovered");
    recoveredTimer = setTimeout(() => {
      recoveredTimer = null;
      set("online");
    }, RECOVERED_MS);
  }
}

/**
 * Liga os eventos do browser ao estado.
 *
 * Só o `offline` escreve — é o único dos dois que não tem falsos positivos.
 * O `online` serve para quem mostra o aviso saber que vale a pena sondar o
 * servidor; a confirmação vem da resposta a essa sondagem, não do evento.
 *
 * @param onBrowserOnline Chamado quando o browser diz que a rede voltou.
 * @returns Função que desliga os ouvintes.
 */
export function watchBrowserConnection(onBrowserOnline: () => void): () => void {
  const offline = () => reportNetworkFailure();
  window.addEventListener("offline", offline);
  window.addEventListener("online", onBrowserOnline);
  return () => {
    window.removeEventListener("offline", offline);
    window.removeEventListener("online", onBrowserOnline);
  };
}
