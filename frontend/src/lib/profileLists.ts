/**
 * src/lib/profileLists.ts
 *
 * O que as três listas do Perfil — lições concluídas, exames de nível e
 * avaliações de progresso — precisam de escrever da mesma maneira: a data
 * curta de uma linha e o id de um painel que abre e fecha.
 *
 * Num ficheiro à parte do `ProfileLevelDrawer.tsx`, e não ao lado do
 * componente: o ESLint recusa um ficheiro que exporte um componente e funções
 * ao mesmo tempo, porque o *fast refresh* deixa de funcionar nele.
 */
import { getActiveLanguage } from "../i18n/language";

/**
 * Uma data ISO no formato curto da língua da interface; cadeia vazia sem data.
 *
 * Uma só função para as três secções: de outro modo a mesma data apareceria
 * escrita de duas maneiras no mesmo ecrã.
 *
 * @param iso A data em ISO 8601, ou null.
 */
export function profileShortDate(iso: string | null): string {
  return iso
    ? new Date(iso).toLocaleDateString(getActiveLanguage(), {
        day: "numeric",
        month: "short",
        year: "numeric",
      })
    : "";
}

/**
 * Um id de painel seguro a partir de um código de nível ou de unidade.
 *
 * Os ids entram no `aria-controls`, que não aceita espaços nem acentos, e um
 * código vazio — que o servidor devolve quando não conhece a unidade — não pode
 * dar o mesmo id para todas as gavetas.
 *
 * @param prefixo Diz de que secção é o painel.
 * @param codigo  O código do nível ou da unidade.
 */
export function profilePanelId(prefixo: string, codigo: string): string {
  return `${prefixo}-${codigo.replace(/[^a-zA-Z0-9_-]/g, "-") || "sem-codigo"}`;
}
