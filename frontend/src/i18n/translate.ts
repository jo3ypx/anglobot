/**
 * src/i18n/translate.ts
 *
 * Consulta de chaves de tradução fora do render.
 *
 * `translateTo` resolve uma chave numa língua dada; `translate` usa a língua
 * activa no momento da chamada. Os hooks usam `translate` dentro de
 * callbacks assíncronos (mensagens de erro, textos por omissão) para não terem
 * de depender de `t`, que muda de identidade sempre que a língua muda (por
 * exemplo, quando uma avaliação liga o inglês forçado). No render usa-se o
 * `t` de `useTranslation`, que volta a renderizar com a mudança de língua.
 */
import { translations } from "./translations";
import { getActiveLanguage, type SupportedLanguage } from "./language";

/**
 * Texto da chave na língua `lang`. Sem entrada nessa língua, usa en-GB;
 * sem chave, devolve `fallback` ou a própria chave.
 */
export function translateTo(
  lang: SupportedLanguage,
  key: string,
  fallback?: string,
): string {
  const entry = translations[key];
  if (!entry) return fallback ?? key;
  return entry[lang] ?? entry["en-GB"] ?? fallback ?? key;
}

/** Texto da chave na língua activa no momento da chamada. */
export function translate(key: string, fallback?: string): string {
  return translateTo(getActiveLanguage(), key, fallback);
}
