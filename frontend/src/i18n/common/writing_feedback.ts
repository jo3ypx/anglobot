/**
 * src/i18n/common/writing_feedback.ts
 *
 * O feedback de uma tarefa de escrita: os pontos fortes, as melhorias e o
 * aviso do tema fora do pedido, de um componente só
 * (components/common/reference/WritingFeedbackView.tsx), mostrado pelo
 * Practice e pelo conteúdo de um step no roadmap.
 *
 * Mais os rótulos dos critérios do Cambridge — os quatro da escrita e os sete
 * da fala —, que o painel de feedback do histórico de avaliações também lê
 * (lib/writingCriteria.ts). Os nomes vindos do servidor estão em
 * services/ai/engines/writing_scoring.py e speaking_scoring.py.
 */
import type { SupportedLanguage } from "../language";

/** Textos do feedback de uma tarefa de escrita: critérios, pontos fortes e melhorias. */
export const writingFeedbackTranslations: Record<string, Record<SupportedLanguage, string>> = {
  criterionCommunicativeAchievement: {
    "en-GB": "Communicative achievement",
    "en-US": "Communicative achievement",
    "pt-PT": "Eficácia comunicativa",
    "pt-BR": "Eficácia comunicativa",
    es: "Eficacia comunicativa",
  },
  criterionContent: {
    "en-GB": "Content",
    "en-US": "Content",
    "pt-PT": "Conteúdo",
    "pt-BR": "Conteúdo",
    es: "Contenido",
  },
  criterionLanguage: {
    "en-GB": "Language",
    "en-US": "Language",
    "pt-PT": "Língua",
    "pt-BR": "Língua",
    es: "Lengua",
  },
  criterionOrganisation: {
    "en-GB": "Organisation",
    "en-US": "Organization",
    "pt-PT": "Organização",
    "pt-BR": "Organização",
    es: "Organización",
  },
  criterionGrammarAndVocabulary: {
    "en-GB": "Grammar and vocabulary",
    "en-US": "Grammar and vocabulary",
    "pt-PT": "Gramática e vocabulário",
    "pt-BR": "Gramática e vocabulário",
    es: "Gramática y vocabulario",
  },
  criterionGrammaticalResource: {
    "en-GB": "Grammatical resource",
    "en-US": "Grammatical resource",
    "pt-PT": "Recursos gramaticais",
    "pt-BR": "Recursos gramaticais",
    es: "Recursos gramaticales",
  },
  criterionLexicalResource: {
    "en-GB": "Lexical resource",
    "en-US": "Lexical resource",
    "pt-PT": "Recursos lexicais",
    "pt-BR": "Recursos lexicais",
    es: "Recursos léxicos",
  },
  criterionDiscourseManagement: {
    "en-GB": "Discourse management",
    "en-US": "Discourse management",
    "pt-PT": "Gestão do discurso",
    "pt-BR": "Gestão do discurso",
    es: "Gestión del discurso",
  },
  criterionInteractiveCommunication: {
    "en-GB": "Interactive communication",
    "en-US": "Interactive communication",
    "pt-PT": "Comunicação interativa",
    "pt-BR": "Comunicação interativa",
    es: "Comunicación interactiva",
  },
  criterionGlobalAchievement: {
    "en-GB": "Global achievement",
    "en-US": "Global achievement",
    "pt-PT": "Desempenho global",
    "pt-BR": "Desempenho global",
    es: "Desempeño global",
  },
  criterionPronunciation: {
    "en-GB": "Pronunciation",
    "en-US": "Pronunciation",
    "pt-PT": "Pronúncia",
    "pt-BR": "Pronúncia",
    es: "Pronunciación",
  },
  practiceWritingCriteria: {
    "en-GB": "Criteria",
    "en-US": "Criteria",
    "pt-PT": "Critérios",
    "pt-BR": "Critérios",
    es: "Criterios",
  },
  practiceWritingImprovements: {
    "en-GB": "What to change",
    "en-US": "What to change",
    "pt-PT": "O que mudar",
    "pt-BR": "O que mudar",
    es: "Qué cambiar",
  },
  practiceWritingMet: {
    "en-GB": "Met",
    "en-US": "Met",
    "pt-PT": "Cumprido",
    "pt-BR": "Cumprido",
    es: "Cumplido",
  },
  practiceWritingModelFailed: {
    "en-GB": "The feedback could not be generated. The counts above are from the app",
    "en-US": "The feedback could not be generated. The counts above are from the app",
    "pt-PT": "Não foi possível gerar o feedback. As contagens acima são da aplicação",
    "pt-BR": "Não foi possível gerar o feedback. As contagens acima são do aplicativo",
    es: "No se pudo generar el comentario. Los recuentos de arriba son de la aplicación",
  },
  practiceWritingNotMet: {
    "en-GB": "To improve",
    "en-US": "To improve",
    "pt-PT": "A melhorar",
    "pt-BR": "A melhorar",
    es: "Por mejorar",
  },
  practiceWritingPossible: {
    "en-GB": "Possible answer",
    "en-US": "Possible answer",
    "pt-PT": "Resposta possível",
    "pt-BR": "Resposta possível",
    es: "Respuesta posible",
  },
  practiceWritingStrength: {
    "en-GB": "Done well",
    "en-US": "Done well",
    "pt-PT": "Bem feito",
    "pt-BR": "Bem feito",
    es: "Bien hecho",
  },
  practiceWritingTopicIn: {
    "en-GB": "mentioned",
    "en-US": "mentioned",
    "pt-PT": "referido",
    "pt-BR": "referido",
    es: "mencionado",
  },
  practiceWritingTopicOut: {
    "en-GB": "not found",
    "en-US": "not found",
    "pt-PT": "não encontrado",
    "pt-BR": "não encontrado",
    es: "no encontrado",
  },
  practiceWritingTopics: {
    "en-GB": "Topics asked for",
    "en-US": "Topics asked for",
    "pt-PT": "Tópicos pedidos",
    "pt-BR": "Tópicos pedidos",
    es: "Temas pedidos",
  },
};
