/**
 * src/lib/writingCriteria.ts
 *
 * Os critérios do Cambridge por que uma tarefa de escrita e uma de fala são
 * avaliadas, do nome que o servidor envia
 * (services/ai/engines/writing_scoring.py e speaking_scoring.py) para a chave
 * do seu rótulo traduzido (i18n/common/writing_feedback.ts).
 *
 * Fica aqui, e não num dos componentes que o lêem, porque é lido por dois —
 * o painel do Practice e o do histórico de avaliações do perfil — e um nome
 * exportado de um ficheiro de componentes parte o Fast Refresh.
 */

/** Nome do critério vindo do servidor → chave de tradução do seu rótulo. */
export const CRITERION_LABEL_KEYS: Record<string, string> = {
  // Escrita.
  content: "criterionContent",
  communicative_achievement: "criterionCommunicativeAchievement",
  organisation: "criterionOrganisation",
  language: "criterionLanguage",
  // Fala. A gramática e o vocabulário são um critério só até ao B2 e partem-se
  // em dois a partir do C1; a pronúncia é avaliada à parte, sobre o áudio.
  grammar_and_vocabulary: "criterionGrammarAndVocabulary",
  grammatical_resource: "criterionGrammaticalResource",
  lexical_resource: "criterionLexicalResource",
  discourse_management: "criterionDiscourseManagement",
  interactive_communication: "criterionInteractiveCommunication",
  global_achievement: "criterionGlobalAchievement",
  pronunciation: "criterionPronunciation",
};
