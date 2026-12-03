/**
 * src/i18n/common/text_tools.ts
 *
 * Os botões de ler em voz alta, ler devagar e traduzir (TextTools), que
 * aparecem nas mensagens do chat e em todas as fichas de estudo.
 */
import type { SupportedLanguage } from "../language";

/** Chave de tradução → texto em cada língua da interface. */
export const textToolsTranslations: Record<string, Record<SupportedLanguage, string>> = {
  hideTranslation: {
    "en-GB": "Hide translation",
    "en-US": "Hide translation",
    "pt-PT": "Ocultar tradução",
    "pt-BR": "Ocultar tradução",
    es: "Ocultar traducción",
  },
  readAloud: {
    "en-GB": "Read aloud",
    "en-US": "Read aloud",
    "pt-PT": "Ler em voz alta",
    "pt-BR": "Ler em voz alta",
    es: "Leer en voz alta",
  },
  slowRead: {
    "en-GB": "Slow read",
    "en-US": "Slow read",
    "pt-PT": "Leitura lenta",
    "pt-BR": "Leitura lenta",
    es: "Lectura lenta",
  },
  stopReadingAloud: {
    "en-GB": "Stop",
    "en-US": "Stop",
    "pt-PT": "Parar",
    "pt-BR": "Parar",
    es: "Detener",
  },
  translateMessage: {
    "en-GB": "Translate",
    "en-US": "Translate",
    "pt-PT": "Traduzir",
    "pt-BR": "Traduzir",
    es: "Traducir",
  },
  translationError: {
    "en-GB": "[Translation error]",
    "en-US": "[Translation error]",
    "pt-PT": "[Erro na tradução]",
    "pt-BR": "[Erro na tradução]",
    es: "[Error en la traducción]",
  },
  translationUnavailable: {
    "en-GB": "[Translation unavailable]",
    "en-US": "[Translation unavailable]",
    "pt-PT": "[Tradução indisponível]",
    "pt-BR": "[Tradução indisponível]",
    es: "[Traducción no disponible]",
  },
};
