/**
 * src/lib/intentionalLogout.ts
 *
 * Flag de logout intencional: impede que o handler de beforeunload do
 * ProtectedRoute mostre o diálogo nativo quando o utilizador faz logout.
 */

/**
 * Fica a `true` a partir do momento em que o logout parte do utilizador. O
 * beforeunload lê-a para distinguir uma saída pedida de um fecho acidental do
 * separador.
 */
export let _intentionalLogout = false;

// Único ponto de escrita da flag a partir de fora deste módulo: um "let"
// exportado não pode ser reatribuído por outro módulo.
export function markIntentionalLogout(): void {
  _intentionalLogout = true;
}
