/**
 * src/i18n/chat/chat.ts
 *
 * Textos do chat: caixa de texto, botão de dica, gravação por voz, botões
 * das mensagens (ler em voz alta, leitura lenta, tradução), aviso de
 * refresh e falha de envio.
 */
import type { SupportedLanguage } from "../language";

/** Textos do chat: caixa de texto, dica, gravação por voz, botões das mensagens e falha de envio. */
export const chatTranslations: Record<string, Record<SupportedLanguage, string>> = {
  typeYourAnswer: {
    "en-GB": "Type your answer",
    "en-US": "Type your answer",
    "pt-PT": "Escreve a tua resposta",
    "pt-BR": "Escreva sua resposta",
    es: "Escribe tu respuesta",
  },
  recordingInProgress: {
    "en-GB": "Recording...",
    "en-US": "Recording...",
    "pt-PT": "A gravar...",
    "pt-BR": "Gravando...",
    es: "Grabando...",
  },
  transcribing: {
    "en-GB": "Transcribing...",
    "en-US": "Transcribing...",
    "pt-PT": "A transcrever...",
    "pt-BR": "Transcrevendo...",
    es: "Transcribiendo...",
  },
  sendMessage: {
    "en-GB": "Send message",
    "en-US": "Send message",
    "pt-PT": "Enviar mensagem",
    "pt-BR": "Enviar mensagem",
    es: "Enviar mensaje",
  },
  recordVoiceMessage: {
    "en-GB": "Record a voice message",
    "en-US": "Record a voice message",
    "pt-PT": "Gravar mensagem de voz",
    "pt-BR": "Gravar mensagem de voz",
    es: "Grabar mensaje de voz",
  },
  translatingText: {
    "en-GB": "Translating text...",
    "en-US": "Translating text...",
    "pt-PT": "A traduzir...",
    "pt-BR": "Traduzindo...",
    es: "Traduciendo...",
  },
  refreshWarning: {
    "en-GB": "Refreshing this page will lose all your progress in this session",
    "en-US": "Refreshing this page will lose all your progress in this session",
    "pt-PT": "Se atualizares esta página, perderás todo o teu progresso nesta sessão",
    "pt-BR": "Ao atualizar esta página, você perderá todo o seu progresso nesta sessão",
    es: "Si actualizas esta página, perderás todo el progreso que hayas realizado en esta sesión",
  },
  micErrorTitle: {
    "en-GB": "Microphone problem",
    "en-US": "Microphone problem",
    "pt-PT": "Problema com o microfone",
    "pt-BR": "Problema com o microfone",
    es: "Problema con el micrófono",
  },
  micAccessDenied: {
    "en-GB": "Microphone access denied. Allow microphone access in the browser and try again",
    "en-US": "Microphone access denied. Allow microphone access in the browser and try again",
    "pt-PT": "Acesso ao microfone negado. Autoriza o acesso ao microfone no navegador e tenta novamente",
    "pt-BR": "Acesso ao microfone negado. Autorize o acesso ao microfone no navegador e tente novamente",
    es: "Acceso al micrófono denegado. Permite el acceso al micrófono en el navegador e inténtalo de nuevo",
  },
  micNotFound: {
    "en-GB": "No microphone found on this device",
    "en-US": "No microphone found on this device",
    "pt-PT": "Não foi encontrado nenhum microfone neste dispositivo",
    "pt-BR": "Nenhum microfone encontrado neste dispositivo",
    es: "No se encontró ningún micrófono en este dispositivo",
  },
  micGenericError: {
    "en-GB": "Could not access the microphone. Try again",
    "en-US": "Could not access the microphone. Try again",
    "pt-PT": "Não foi possível aceder ao microfone. Tenta novamente",
    "pt-BR": "Não foi possível acessar o microfone. Tente novamente",
    es: "No se pudo acceder al micrófono. Inténtalo de nuevo",
  },
  transcriptionFailedRetry: {
    "en-GB": "Your answer couldn't be transcribed. The recording is kept: select “Retry” to send it",
    "en-US": "Your answer couldn't be transcribed. The recording is kept: select “Retry” to send it",
    "pt-PT": "Não foi possível transcrever a tua resposta. A gravação ficou guardada: carrega em “Tentar novamente” para a enviar",
    "pt-BR": "Não foi possível transcrever sua resposta. A gravação foi guardada: selecione “Tentar novamente” para enviá-la",
    es: "No se pudo transcribir tu respuesta. La grabación se ha guardado: selecciona “Reintentar” para enviarla",
  },
  transcriptionFailed: {
    "en-GB": "Transcription failed. Try recording again",
    "en-US": "Transcription failed. Try recording again",
    "pt-PT": "A transcrição falhou. Tenta gravar novamente",
    "pt-BR": "A transcrição falhou. Tente gravar novamente",
    es: "La transcripción falló. Intenta grabar de nuevo",
  },
  userAvatarAlt: {
    "en-GB": "User",
    "en-US": "User",
    "pt-PT": "Utilizador",
    "pt-BR": "Usuário",
    es: "Usuario",
  },
  showHideTranslation: {
    "en-GB": "Show/hide translation",
    "en-US": "Show/hide translation",
    "pt-PT": "Mostrar/ocultar tradução",
    "pt-BR": "Mostrar/ocultar tradução",
    es: "Mostrar/ocultar traducción",
  },
  translationDisabledDuringAssessment: {
    "en-GB": "Translation disabled during assessment",
    "en-US": "Translation disabled during assessment",
    "pt-PT": "Tradução desactivada durante a avaliação",
    "pt-BR": "Tradução desativada durante a avaliação",
    es: "Traducción desactivada durante la evaluación",
  },
  newMessagesBelow: {
    "en-GB": "New messages",
    "en-US": "New messages",
    "pt-PT": "Novas mensagens",
    "pt-BR": "Novas mensagens",
    es: "Nuevos mensajes",
  },
  reviewModeReadOnly: {
    "en-GB": "You're viewing a saved copy of this lesson - read only",
    "en-US": "You're viewing a saved copy of this lesson - read only",
    "pt-PT": "Estás a ver uma cópia gravada desta lição - só de leitura",
    "pt-BR": "Você está vendo uma cópia salva desta lição - somente leitura",
    es: "Estás viendo una copia guardada de esta lección - solo lectura",
  },
  chatSendFailed: {
    "en-GB": "Error sending message",
    "en-US": "Error sending message",
    "pt-PT": "Não foi possível enviar a mensagem",
    "pt-BR": "Não foi possível enviar a mensagem",
    es: "No se pudo enviar el mensaje",
  },
};
