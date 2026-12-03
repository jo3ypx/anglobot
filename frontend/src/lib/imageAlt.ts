/**
 * src/lib/imageAlt.ts
 *
 * O texto alternativo de uma imagem do exame ou do Progress Check: a descrição
 * escrita para ela nas fixtures (`image_alt.json` ao lado
 * do `.txt`, que o loader junta ao conteúdo como `image_alts`, com a chave
 * igual ao caminho da imagem), ou o texto genérico do componente.
 */

/** O conteúdo de um exercício com as descrições das imagens. */
export interface WithImageAlts {
  /** Descrição de cada imagem, indexada pelo caminho da imagem. */
  image_alts?: Record<string, string>;
}

/**
 * Escolhe a descrição a pôr no `alt`. Uma descrição só de espaços conta como
 * ausente e cai no texto genérico.
 *
 * @param content  o conteúdo do exercício.
 * @param path     o caminho da imagem, como está no conteúdo.
 * @param fallback o texto genérico (ex.: "Photo A").
 * @param label    opcional: posto antes da descrição ("Photo A: …").
 */
export function imageAlt(content: WithImageAlts | null | undefined, path: string, fallback: string, label?: string): string {
  const description = content?.image_alts?.[path]?.trim();
  if (!description) return fallback;
  return label ? `${label}: ${description}` : description;
}
