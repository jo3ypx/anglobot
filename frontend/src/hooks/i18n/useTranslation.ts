/**
 * src/hooks/i18n/useTranslation.ts
 *
 * Hook de tradução da interface. Volta a renderizar o componente quando a
 * língua activa muda (evento `LANG_CHANGE_EVENT` de `i18n/language.ts`: muda
 * a língua escolhida, a variante de aprendizagem ou o inglês forçado das
 * avaliações).
 *
 * Uso:
 *   const { t } = useTranslation();
 *   t("continueJourney")  →  "Continuar Jornada"  (com a língua pt-PT)
 *
 * Sem entrada na língua activa, `t` usa en-GB; sem chave, devolve o
 * `fallback` ou a própria chave. Fora do render (callbacks assíncronos),
 * usar `translate` de `i18n/translate.ts`.
 *
 * A subscrição é feita com `useSyncExternalStore` e não com
 * `useState` + `useEffect`. A língua é estado de módulo, fora do React, e
 * quem a define são efeitos de montagem — o selector das páginas de
 * autenticação aplica a escolha guardada num `useEffect`. Um efeito só corre
 * depois de o React pintar: com a subscrição dentro de um efeito, o evento
 * disparado por outro efeito da mesma montagem chega antes de o ouvinte
 * existir, perde-se, e o componente fica com a língua do primeiro render sem
 * nunca mais voltar a renderizar. O `useSyncExternalStore` subscreve na fase
 * de commit e volta a ler a língua depois de subscrever, o que fecha essa
 * janela.
 */

import { useCallback, useSyncExternalStore } from "react";
import { getActiveLanguage, LANG_CHANGE_EVENT } from "../../i18n/language";
import { translateTo } from "../../i18n/translate";

/** Liga o ouvinte da mudança de língua e devolve a função que o desliga. */
function subscribeToLanguage(onChange: () => void): () => void {
  window.addEventListener(LANG_CHANGE_EVENT, onChange);
  return () => window.removeEventListener(LANG_CHANGE_EVENT, onChange);
}

/**
 * Devolve `t` (traduz uma chave na língua activa) e `lang` (a própria língua
 * activa). O `t` é recriado sempre que a língua muda, para os componentes que
 * dependem dele voltarem a renderizar.
 */
export function useTranslation() {
  // getActiveLanguage devolve uma string, que serve de instantâneo estável:
  // o React só volta a renderizar quando o valor muda de facto. A terceira
  // função é o instantâneo do servidor, igual ao do cliente.
  const lang = useSyncExternalStore(
    subscribeToLanguage,
    getActiveLanguage,
    getActiveLanguage,
  );

  const t = useCallback(
    (key: string, fallback?: string): string => translateTo(lang, key, fallback),
    [lang],
  );

  return { t, lang };
}
