/**
 * src/i18n/onboarding/voice_selection.ts
 *
 * Escolha da voz do bot: ecrã do onboarding (VoiceSelection.tsx) e nomes
 * das vozes. Os nomes e "stopPreview"/"playPreview" são usados também em
 * VoiceSection.tsx (definições) e VariantSwitchModal.tsx.
 */
import type { SupportedLanguage } from "../language";

/** O título e a linha de explicação do ecrã de escolha da voz. */
export const onboardingVoiceSelectionTranslations: Record<string, Record<SupportedLanguage, string>> = {
  chooseVoice: {
    "en-GB": "Choose AngloBot's voice",
    "en-US": "Choose AngloBot's voice",
    "pt-PT": "Escolhe a voz do AngloBot",
    "pt-BR": "Escolha a voz do AngloBot",
    es: "Elige la voz de AngloBot",
  },
  selectVoice: {
    "en-GB": "Select the voice profile you feel most comfortable listening to",
    "en-US": "Select the voice profile you feel most comfortable listening to",
    "pt-PT": "Seleciona o perfil de voz que aches mais confortável de ouvir",
    "pt-BR": "Selecione o perfil de voz que você achar mais confortável de ouvir",
    es: "Selecciona el perfil de voz con el que te sientas más cómodo al escucharlo",
  },
};
