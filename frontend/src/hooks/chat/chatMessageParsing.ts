/**
 * src/hooks/chat/chatMessageParsing.ts
 *
 * Funções puras que tratam a resposta do modelo antes de ser mostrada:
 * limpeza de marcadores de controlo e formatação do texto. Usadas por
 * `useChatMessages.ts` (free talk e mensagens de abertura do exame e do
 * Progress Check).
 */

/**
 * Prepara o texto do modelo para ser mostrado no chat: retira aspas e
 * marcadores de controlo, normaliza "Definition:", "Example:" e "Note:",
 * e separa em parágrafos as perguntas e as opções A) a D).
 *
 * @param rawText Texto devolvido pelo modelo.
 * @returns Texto formatado, ou string vazia quando `rawText` é vazio.
 */
export const formatLLMResponse = (rawText: string): string => {
  if (!rawText) return "";
  return rawText
    .replace(/"/g, "")
    .replace(/^'|'$/g, "")
    .replace(/^(Here's your next question:|Here's a new question:)\s*/i, "")
    // Marcador de conversa bloqueada do Free Talk. Aceita parêntesis rectos
    // ou curvos, porque o modelo usa por vezes "(CONVERSATION_BLOCKED)".
    .replace(/[[(]CONVERSATION_BLOCKED[\])]/gi, "")
    .replace(/^---BUBBLE---$/gm, "")
    .replace(/^_Example:/gm, "Example:")
    .replace(/_Example:/g, "Example:")
    .replace(/\n?(\*{0,2}Definition:\*{0,2})/g, "\n\n**Definition:**")
    .replace(/\n?(Example sentence:)/gi, "\n\nExample sentence:")
    .replace(/\n?(Example:)/gi, "\n\nExample:")
    .replace(/\n?(\*{0,2}Note:\*{0,2})/gi, "\n\n**Note:**")
    .replace(
      / +(Now,? (?:let's|let us) (?:check|test|practice|practise))/gi,
      "\n\n$1",
    )
    .replace(/ +(Can you (?:complete|fill|answer|tell))/gi, "\n\n$1")
    .replace(/ +(Please (?:complete|fill|answer))/gi, "\n\n$1")
    .replace(/\?(\s*)/g, "?\n\n")
    .replace(/\s(A\))/g, "\n\nA)")
    .replace(/\s(B\))/g, "\n\nB)")
    .replace(/\s(C\))/g, "\n\nC)")
    .replace(/\s(D\))/g, "\n\nD)")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
};

/**
 * Obtém o texto de uma resposta da API do chat, procurando por esta ordem
 * os campos `answer`, `message`, `response` e `text`.
 *
 * @param data Corpo da resposta, já convertido de JSON, ou uma string.
 * @returns O texto sem espaços nas pontas, ou string vazia.
 */
export const extractTextFromJSON = (data: unknown): string => {
  if (!data) return "";
  const record = data as Record<string, unknown>;
  const text =
    record.answer ??
    record.message ??
    record.response ??
    record.text ??
    (typeof data === "string" ? data : "");
  return typeof text === "string" ? text.trim() : String(text).trim();
};
