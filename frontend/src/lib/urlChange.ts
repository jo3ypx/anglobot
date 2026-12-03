/**
 * src/lib/urlChange.ts
 *
 * Aviso de que o URL mudou sem passar pelo React Router.
 *
 * O `useLocation()` do router só repara nas navegações que passam por ele, e
 * há um sítio que escreve no histórico directamente para não haver re-render
 * nem animação de página: o free talk aberto a partir do hub do Practice
 * (pages/dashboard/practice/Practice.tsx). Quem o faz dispara este evento, e
 * quem depende do caminho actual — o título do separador
 * (components/common/DocumentTitle.tsx) — ouve-o.
 */

/** Nome do evento disparado em `window` quando o URL muda fora do router. */
export const URL_CHANGED_EVENT = "anglobot:url-changed";

/**
 * Dispara `URL_CHANGED_EVENT`. Chamar logo a seguir a um
 * `history.pushState`/`replaceState` feito à mão.
 */
export function notifyUrlChanged(): void {
  window.dispatchEvent(new Event(URL_CHANGED_EVENT));
}
