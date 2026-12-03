/**
 * src/lib/hcaptchaLanguage.ts
 *
 * A língua do hCaptcha (`languageOverride`) a partir da língua da interface: o
 * desafio aparece na língua em que o aluno está a ler a página.
 */

/**
 * Reduz a língua da interface ao código que o hCaptcha aceita. As variantes
 * `pt-PT` e `pt-BR` caem ambas em `pt`, e tudo o que não for português nem
 * espanhol cai em inglês.
 */
export function hcaptchaLanguage(interfaceLanguage: string): string {
  if (interfaceLanguage.startsWith("pt")) return "pt";
  if (interfaceLanguage.startsWith("es")) return "es";
  return "en";
}
