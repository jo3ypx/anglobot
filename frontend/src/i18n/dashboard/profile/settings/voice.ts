/**
 * src/i18n/dashboard/profile/settings/voice.ts
 *
 * Secção "Voz do AngloBot" das definições do perfil.
 */
import type { SupportedLanguage } from "../../../language";

/** O título da secção e o título e corpo do modal que confirma a gravação. */
export const settingsVoiceTranslations: Record<string, Record<SupportedLanguage, string>> = {
  botVoiceHint: {
    "en-GB": "The voice that reads AngloBot's messages out loud",
    "en-US": "The voice that reads AngloBot's messages out loud",
    "pt-PT": "A voz que lê em voz alta as mensagens do AngloBot",
    "pt-BR": "A voz que lê em voz alta as mensagens do AngloBot",
    es: "La voz que lee en voz alta los mensajes de AngloBot",
  },
  botVoice: {
    "en-GB": "Change AngloBot's voice",
    "en-US": "Change AngloBot's voice",
    "pt-PT": "Alterar a voz do AngloBot",
    "pt-BR": "Mudar a voz do AngloBot",
    es: "Cambiar la voz de AngloBot",
  },
  voiceSavedModalTitle: {
    "en-GB": "Voice updated",
    "en-US": "Voice updated",
    "pt-PT": "Voz atualizada",
    "pt-BR": "Voz atualizada",
    es: "Voz actualizada",
  },
  voiceSavedModalBody: {
    "en-GB": "AngloBot's voice was saved successfully",
    "en-US": "AngloBot's voice was saved successfully",
    "pt-PT": "A voz do AngloBot foi guardada com sucesso",
    "pt-BR": "A voz do AngloBot foi salva com sucesso",
    es: "La voz de AngloBot se ha guardado correctamente",
  },
};
