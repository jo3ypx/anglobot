/**
 * src/i18n/chat/free_talk/free_talk.ts
 *
 * Traduções do modo free talk.
 *
 * "en-GB" é o texto de origem. O "en-US" difere dele só nos pares
 * ortográficos britânico-americano sem ambiguidade (colour/color,
 * organise/organize, centre/center, ...). Onde não há diferença ortográfica
 * conhecida, as duas entradas ficam idênticas de propósito: só a grafia
 * diverge, e não a frase.
 */
import type { SupportedLanguage } from "../../language";

/** Textos do modo free talk. */
export const freeTalkTranslations: Record<string, Record<SupportedLanguage, string>> = {
  loadingChat: {
    "en-GB": "Loading chat...",
    "en-US": "Loading chat...",
    "pt-PT": "A carregar o chat...",
    "pt-BR": "Carregando o chat...",
    es: "Cargando el chat...",
  },
  suggestedReplies: {
    "en-GB": "Suggested replies",
    "en-US": "Suggested replies",
    "pt-PT": "Sugestões de resposta",
    "pt-BR": "Sugestões de resposta",
    es: "Respuestas sugeridas",
  },
  suggestedRepliesLabel: {
    "en-GB": "Choose a reply",
    "en-US": "Choose a reply",
    "pt-PT": "Escolhe uma resposta",
    "pt-BR": "Escolha uma resposta",
    es: "Elige una respuesta",
  },
  suggestedRepliesNone: {
    "en-GB": "No suggestions this time - just write what you want to say",
    "en-US": "No suggestions this time - just write what you want to say",
    "pt-PT": "Sem sugestões desta vez - escreve o que quiseres dizer",
    "pt-BR": "Sem sugestões desta vez - escreva o que você quiser dizer",
    es: "Sin sugerencias esta vez: escribe lo que quieras decir",
  },
  changeTopic: {
    "en-GB": "Change topic",
    "en-US": "Change topic",
    "pt-PT": "Mudar o tópico",
    "pt-BR": "Mudar o tópico",
    es: "Cambiar tema",
  },
  changeTopicLabel: {
    "en-GB": "Pick a topic",
    "en-US": "Pick a topic",
    "pt-PT": "Escolher um tópico",
    "pt-BR": "Escolher um tópico",
    es: "Eligir un tema",
  },
  conversationBlocked: {
    "en-GB": "You've had enough warnings. All your conversations are blocked, and anything unfinished here is lost. You can come back at {time}",
    "en-US": "You've had enough warnings. All your conversations are blocked, and anything unfinished here is lost. You can come back at {time}",
    "pt-PT": "Já recebeste avisos suficientes. Todas as tuas conversas ficam bloqueadas, e o que estava por acabar aqui perde-se. Podes voltar às {time}",
    "pt-BR": "Você já recebeu avisos suficientes. Todas as suas conversas ficam bloqueadas, e o que estava por terminar aqui se perde. Você pode voltar às {time}",
    es: "Ya recibiste suficientes avisos. Todas tus conversaciones quedan bloqueadas, y lo que estaba sin terminar aquí se pierde. Puedes volver a las {time}",
  },
  chatBlockedBody: {
    "en-GB": "You're blocked from all AngloBot conversations for offensive language. You can come back at {time}",
    "en-US": "You're blocked from all AngloBot conversations for offensive language. You can come back at {time}",
    "pt-PT": "Estás bloqueado de todas as conversas com o AngloBot por linguagem ofensiva. Podes voltar às {time}",
    "pt-BR": "Você está bloqueado de todas as conversas com o AngloBot por linguagem ofensiva. Você pode voltar às {time}",
    es: "Estás bloqueado de todas las conversaciones con AngloBot por lenguaje ofensivo. Puedes volver a las {time}",
  },
  // Só nas avaliações: o bloqueio leva com ele a tentativa que estava aberta, e
  // a tentativa conta para o período de espera do exame ou do Progress Check.
  chatBlockedAssessmentNote: {
    "en-GB": "If you had an attempt open, it stays unfinished and still counts towards the {days}-day wait.",
    "en-US": "If you had an attempt open, it stays unfinished and still counts towards the {days}-day wait.",
    "pt-PT": "Se tinhas uma tentativa começada, ela fica por acabar e conta na mesma para os {days} dias de espera.",
    "pt-BR": "Se você tinha uma tentativa começada, ela fica inacabada e conta do mesmo jeito para os {days} dias de espera.",
    es: "Si tenías un intento empezado, se queda sin terminar y cuenta igualmente para los {days} días de espera.",
  },
  conversationBlockedModalTitle: {
    "en-GB": "Conversation blocked",
    "en-US": "Conversation blocked",
    "pt-PT": "Conversa bloqueada",
    "pt-BR": "Conversa bloqueada",
    es: "Conversación bloqueada",
  },
  conversationBlockedModalConfirm: {
    "en-GB": "Back to practice",
    "en-US": "Back to practice",
    "pt-PT": "Voltar à prática",
    "pt-BR": "Voltar à prática",
    es: "Volver a la práctica",
  },
};
