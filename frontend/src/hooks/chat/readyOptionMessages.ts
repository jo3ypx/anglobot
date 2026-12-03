/**
 * src/hooks/chat/readyOptionMessages.ts
 *
 * Respostas do bot aos botões de arranque "I'm ready" e "Give me a moment",
 * iguais no placement, na lição, no exame, no Progress Check e na aula de
 * exercícios do Practice. Quem as desenha é o `ReadyGate`, por baixo dos
 * botões; nenhuma delas entra no histórico de mensagens.
 *
 * Ficam em inglês, como o resto da conversa; o aluno pode traduzi-las com o
 * botão "Translate" da mensagem.
 *
 * Os cliques não deixam bolha do aluno na conversa: a escolha vê-se no botão
 * destacado, e uma bolha por cada "Give me a moment" enche o chat de
 * repetições antes de o step começar.
 */

/** Resposta do bot a "Give me a moment". */
export const MORE_TIME_REPLY =
  "No problem — take your time. Press **I'm ready** whenever you want to begin.";

/** Resposta do bot quando o browser recusa o fullscreen pedido por "I'm ready". */
export const FULLSCREEN_REFUSED_REPLY =
  "Please allow fullscreen mode to begin. Click **I'm ready** again to try.";
