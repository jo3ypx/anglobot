/**
 * src/i18n/chat/header.ts
 *
 * Textos do cabeçalho do chat (títulos do placement, free talk, lição e
 * prática) e nomes dos steps e módulos, usados também no roadmap e nos
 * exercícios.
 */
import type { SupportedLanguage } from "../language";

/**
 * Chave de tradução → texto em cada língua da interface. `practiceChatTitle`
 * tem o marcador {name}, que quem a usa substitui pelo nome do exercício.
 */
export const chatHeaderTranslations: Record<string, Record<SupportedLanguage, string>> = {
  placementChatTitle: {
    "en-GB": "English placement test",
    "en-US": "English placement test",
    "pt-PT": "Teste de proficiência inicial",
    "pt-BR": "Teste de nivelamento",
    es: "Prueba de nivel",
  },
  freeTalkChatTitle: {
    "en-GB": "Free talk",
    "en-US": "Free talk",
    "pt-PT": "Conversa livre",
    "pt-BR": "Conversa livre",
    es: "Conversación libre",
  },
  newLessonChatTitle: {
    "en-GB": "New lesson",
    "en-US": "New lesson",
    "pt-PT": "Nova lição",
    "pt-BR": "Nova lição",
    es: "Nueva lección",
  },
  practiceChatTitle: {
    "en-GB": "Practice: {name}",
    "en-US": "Practice: {name}",
    "pt-PT": "Prática: {name}",
    "pt-BR": "Prática: {name}",
    es: "Práctica: {name}",
  },
};
