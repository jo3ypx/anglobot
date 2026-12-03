/**
 * src/hooks/dashboard/sidebar/sidebarTypes.ts
 *
 * Tipos partilhados por useSidebarData.ts e useVariantSwitch.ts: variante,
 * dados do utilizador mostrados na barra lateral e estado de cada variante.
 */

/** A variante de inglês em que o aluno está a estudar. */
export type EnglishVariant = "UK" | "US";

/** Os campos do utilizador que a barra lateral mostra. */
export interface UserMeta {
  /** Primeiro nome, usado no cumprimento e nas iniciais. */
  first_name: string;
  /** Apelido, usado na segunda inicial. */
  last_name: string;
  /** Nome de utilizador, usado como recurso quando não há nomes. */
  username: string;
  /** URL da fotografia, ou null quando não tem: nesse caso mostram-se as iniciais. */
  avatar: string | null;
}

/** O estado de uma das duas variantes no perfil do aluno. */
export interface VariantState {
  /** true depois de a variante ter sido usada pelo menos uma vez. */
  initialized: boolean;
  /** O identificador da voz escolhida para o bot nesta variante. */
  bot_voice: string;
}
