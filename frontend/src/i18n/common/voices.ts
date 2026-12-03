/**
 * src/i18n/common/voices.ts
 *
 * Os nomes das vozes do bot (masculina, feminina, o número). Escolhem-se
 * no onboarding e aparecem nas definições do perfil, na troca de
 * variante e no roleplay do Practice; o lib/botVoices.ts é a tabela.
 */
import type { SupportedLanguage } from "../language";

/**
 * Chave de tradução → texto em cada língua da interface. `voiceNumberLabel`
 * tem o marcador {number}, que quem a usa substitui pelo número da voz.
 */
export const voiceTranslations: Record<string, Record<SupportedLanguage, string>> = {
  voiceFemale: {
    "en-GB": "Female",
    "en-US": "Female",
    "pt-PT": "Feminina",
    "pt-BR": "Feminina",
    es: "Femenina",
  },
  voiceMale: {
    "en-GB": "Male",
    "en-US": "Male",
    "pt-PT": "Masculina",
    "pt-BR": "Masculina",
    es: "Masculina",
  },
  voiceNumberLabel: {
    "en-GB": "Voice {number}",
    "en-US": "Voice {number}",
    "pt-PT": "Voz {number}",
    "pt-BR": "Voz {number}",
    es: "Voz {number}",
  },
};
