/**
 * src/hooks/chat/useChatSend.ts
 *
 * Envio da mensagem da caixa de texto do chat (`onSend`): a resposta a uma
 * pergunta do placement, ou uma mensagem do free talk. A lição com guião e a
 * aula de exercícios do Practice têm o seu próprio envio (ChatInterface).
 */
import type { LessonContext } from "../../types";
import type { SendMessageParams } from "./useChatMessages";

/** O que decide para onde vai o texto da caixa. */
interface UseChatSendParams {
  /* Placement */
  /** true na rota do teste de nivelamento. */
  isAssessmentMode: boolean;
  /** true depois de o teste ter começado. */
  testStarted: boolean;
  /** true enquanto houver uma pergunta por responder. */
  hasPlacementQuestion: boolean;
  /** true depois do fim do teste; a partir daí o texto deixa de ser resposta. */
  placementCompleted: boolean;
  /** Submete o texto como resposta à pergunta em curso. */
  submitAssessmentAnswer: (answer: string) => Promise<void>;

  /* Free talk */
  /** true na conversa livre. */
  isFreeTalkMode: boolean;
  /** true com a conversa bloqueada por moderação: não sai nada. */
  conversationBlocked: boolean;
  /** Fecha os painéis laterais do chat antes de enviar. */
  closePanels: () => void;
  /** O modo da conversa, enviado no campo `mode`. */
  chatMode: string;
  /** Contexto enviado com a mensagem (o topic_hint de um free talk com tema). */
  lessonContext: LessonContext | null;
  /** A variante de inglês em que o modelo responde. */
  variant: string;

  /* Mensagens */
  /** O texto que está na caixa. */
  inputText: string;
  /** Escreve o texto da caixa; usado para a esvaziar depois de submeter. */
  setInputText: (text: string) => void;
  /** Envia o texto da caixa ao /api/chat/ e junta a resposta à conversa. */
  handleSend: (params: SendMessageParams) => Promise<void>;
}

/** A acção que o botão de enviar e a tecla Enter chamam. */
interface UseChatSendReturn {
  /** Envia o texto da caixa para o destino do modo em curso. */
  onSend: () => Promise<void>;
}

/** Escolhe o destino do texto da caixa conforme o modo da sessão. */
export function useChatSend({
  isAssessmentMode,
  testStarted,
  hasPlacementQuestion,
  placementCompleted,
  submitAssessmentAnswer,
  isFreeTalkMode,
  conversationBlocked,
  closePanels,
  chatMode,
  lessonContext,
  variant,
  inputText,
  setInputText,
  handleSend,
}: UseChatSendParams): UseChatSendReturn {
  /**
   * Com a conversa do free talk bloqueada, não envia nada. No placement,
   * submete o texto como resposta à pergunta actual. No free talk, envia a
   * mensagem ao modelo.
   */
  const onSend = async () => {
    if (isFreeTalkMode && conversationBlocked) return;

    if (isFreeTalkMode) closePanels();

    if (
      isAssessmentMode &&
      testStarted &&
      hasPlacementQuestion &&
      !placementCompleted
    ) {
      await submitAssessmentAnswer(inputText.trim());
      setInputText("");
      return;
    }

    await handleSend({ chatMode, lessonContext, variant });
  };

  return { onSend };
}
