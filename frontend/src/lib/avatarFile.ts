/**
 * src/lib/avatarFile.ts
 *
 * Os limites do avatar, conferidos no browser antes de enviar — os
 * mesmos do servidor (views/account/profile.py: AVATAR_MAX_SIZE_MB e os tipos
 * aceites).
 */

/** Tipos MIME de imagem aceites para o avatar. */
export const AVATAR_TYPES = ["image/jpeg", "image/png", "image/webp", "image/gif"] as const;

/** Tamanho máximo do ficheiro do avatar, em bytes (2 MB). */
export const AVATAR_MAX_BYTES = 2 * 1024 * 1024;

/** A chave de i18n do problema do ficheiro, ou null se pode ser enviado. */
export function avatarFileProblem(file: { type: string; size: number }): string | null {
  if (!(AVATAR_TYPES as readonly string[]).includes(file.type)) return "avatarWrongType";
  if (file.size > AVATAR_MAX_BYTES) return "avatarTooLarge";
  return null;
}
