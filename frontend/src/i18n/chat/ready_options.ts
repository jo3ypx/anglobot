/**
 * src/i18n/chat/ready_options.ts
 *
 * Textos dos botões de arranque do chat (placement, lição, exame e Progress
 * Check). As mensagens do chat que estes botões originam ficam em inglês.
 */
import type { SupportedLanguage } from "../language";

/** Os rótulos dos dois botões: começar agora, ou pedir mais um momento. */
export const readyOptionsTranslations: Record<string, Record<SupportedLanguage, string>> = {
  imReady: {
    "en-GB": "Let's do it!",
    "en-US": "Let's do it!",
    "pt-PT": "Vamos a isso!",
    "pt-BR": "Vamos lá!",
    es: "¡Vamos a hacerlo!",
  },
  giveMeAMoment: {
    "en-GB": "Give me a moment",
    "en-US": "Give me a moment",
    "pt-PT": "Preciso de um momento",
    "pt-BR": "Preciso de um momento",
    es: "Necesito un momento",
  },
};
