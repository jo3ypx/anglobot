/**
 * src/i18n/common/recordings.ts
 *
 * A tabela das gravações do aluno (RecordingsModal), aberta a partir da
 * lição, do Practice e do conteúdo de um step no roadmap.
 */
import type { SupportedLanguage } from "../language";

/** Textos da tabela das gravações do aluno. */
export const recordingsTranslations: Record<string, Record<SupportedLanguage, string>> = {
  analysePronunciation: {
    "en-GB": "Check my pronunciation",
    "en-US": "Check my pronunciation",
    "pt-PT": "Analisar a minha pronúncia",
    "pt-BR": "Analisar minha pronúncia",
    es: "Analizar mi pronunciación",
  },
  deleteRecording: {
    "en-GB": "Delete recording",
    "en-US": "Delete recording",
    "pt-PT": "Apagar gravação",
    "pt-BR": "Apagar gravação",
    es: "Eliminar grabación",
  },
  listenRecording: {
    "en-GB": "Listen to the recording ({duration})",
    "en-US": "Listen to the recording ({duration})",
    "pt-PT": "Ouvir a gravação ({duration})",
    "pt-BR": "Ouvir a gravação ({duration})",
    es: "Escuchar la grabación ({duration})",
  },
  pauseRecording: {
    "en-GB": "Pause the recording ({duration})",
    "en-US": "Pause the recording ({duration})",
    "pt-PT": "Pausar a gravação ({duration})",
    "pt-BR": "Pausar a gravação ({duration})",
    es: "Pausar la grabación ({duration})",
  },
  recordingClear: {
    "en-GB": "I understood you well",
    "en-US": "I understood you well",
    "pt-PT": "Percebi-te bem",
    "pt-BR": "Entendi você bem",
    es: "Te entendí bien",
  },
  recordingNotClear: {
    "en-GB": "I didn't catch all of that - try again a bit slower",
    "en-US": "I didn't catch all of that - try again a bit slower",
    "pt-PT": "Não apanhei tudo - experimenta outra vez, mais devagar",
    "pt-BR": "Não peguei tudo - tente de novo, mais devagar",
    es: "No lo capté todo: inténtalo otra vez, más despacio",
  },
  recordingClarityTooShort: {
    "en-GB": "Too short to tell - record a couple of seconds more",
    "en-US": "Too short to tell - record a couple of seconds more",
    "pt-PT": "Curta de mais para dizer - grava mais uns segundos",
    "pt-BR": "Curta demais para dizer - grave mais alguns segundos",
    es: "Demasiado corta para saberlo: graba unos segundos más",
  },
  recordingClarityUnavailable: {
    "en-GB": "I couldn't check this one - try again in a moment",
    "en-US": "I couldn't check this one - try again in a moment",
    "pt-PT": "Não consegui analisar esta - tenta outra vez daqui a pouco",
    "pt-BR": "Não consegui analisar esta - tente de novo daqui a pouco",
    es: "No pude analizarla: inténtalo otra vez dentro de un momento",
  },
  recordingsEmpty: {
    "en-GB": "You haven't kept any recordings yet",
    "en-US": "You haven't kept any recordings yet",
    "pt-PT": "Ainda não guardaste nenhuma gravação",
    "pt-BR": "Você ainda não guardou nenhuma gravação",
    es: "Todavía no has guardado ninguna grabación",
  },
  recordingsFailed: {
    "en-GB": "Could not load your recordings",
    "en-US": "Could not load your recordings",
    "pt-PT": "Não foi possível carregar as tuas gravações",
    "pt-BR": "Não foi possível carregar suas gravações",
    es: "No se pudieron cargar tus grabaciones",
  },
  recordingsLoading: {
    "en-GB": "Opening your recordings...",
    "en-US": "Opening your recordings...",
    "pt-PT": "A abrir as tuas gravações...",
    "pt-BR": "Abrindo suas gravações...",
    es: "Abriendo tus grabaciones...",
  },
  yourRecordings: {
    "en-GB": "Your recordings",
    "en-US": "Your recordings",
    "pt-PT": "As tuas gravações",
    "pt-BR": "Suas gravações",
    es: "Tus grabaciones",
  },
};
