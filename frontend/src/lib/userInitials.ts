/**
 * src/lib/userInitials.ts
 *
 * Iniciais mostradas no lugar da fotografia quando o utilizador não tem
 * avatar.
 */

/** Primeiro carácter de um texto, sem espaços nas pontas, em maiúscula. */
function firstLetter(value: string | null | undefined): string {
  const first = Array.from((value ?? "").trim())[0];
  return first ? first.toLocaleUpperCase() : "";
}

/**
 * Inicial do primeiro nome seguida da inicial do último nome (opcional).
 * Sem nomes, usa a inicial do username; sem nada, devolve "".
 */
export function getUserInitials(
  firstName: string | null | undefined,
  lastName: string | null | undefined,
  username?: string | null,
): string {
  const initials = firstLetter(firstName) + firstLetter(lastName);
  return initials || firstLetter(username);
}
