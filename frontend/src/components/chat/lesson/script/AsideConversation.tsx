/**
 * src/components/chat/lesson/script/AsideConversation.tsx
 *
 * A conversa ao lado da tarefa (hooks/chat/lesson/useAsideConversation.ts): as
 * perguntas livres do aluno e as respostas do bot, os avisos e a pista de
 * voltar ao inglês. Só aparece quando o aluno pergunta; a tarefa fica no seu
 * sítio.
 *
 * Duas formas, pelo espaço:
 * - "panel" (ecrãs largos): coluna à direita do chat, com o seu scroll;
 * - "sheet" (ecrãs estreitos): folha por cima da caixa de texto, com a tarefa
 *   ainda à vista por cima dela.
 * Fecha-se com o X ou com Escape; o foco não fica preso (a tarefa continua
 * utilizável). As mensagens novas são anunciadas ao leitor de ecrã sem lhe
 * roubar o foco.
 */
import React, { useEffect, useRef } from "react";
import { MessageCircleQuestion, X } from "lucide-react";
import ChatMessage from "../../ChatMessage";
import { TypingIndicator } from "../../TypingIndicator";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import type { ModerationNotice } from "../../../../lib/lessonScript";

/** Uma mensagem da conversa ao lado (das lições com guião ou da aula do Practice). */
export type AsideItem =
  | { id: string | number; kind: "bot" | "user"; text: string }
  | { id: string | number; kind: "moderation"; moderation: ModerationNotice }
  | { id: string | number; kind: "hint"; english: string };
import { LanguageHintBox, ModerationNoticeBox } from "./ScriptNotices";

/** Props do `AsideConversation`. */
interface AsideConversationProps {
  /** Mensagens, avisos de moderação e pistas de língua, pela ordem em que saíram. */
  events: AsideItem[];
  /** Pergunta do bot à espera de resposta; null quando não há nenhuma. */
  pending: string | null;
  /** Indicador de escrita sem a pergunta pendente (a pergunta já está na lista). */
  typing?: boolean;
  /** "panel" na coluna ao lado da lição, "sheet" na gaveta dos ecrãs estreitos. */
  layout: "panel" | "sheet";
  /** Fecha a conversa ao lado. */
  onClose: () => void;
  /** Põe uma frase na caixa de texto (a versão inglesa da pista de língua). */
  onUseSentence?: (text: string) => void;
  /** Língua da tradução das mensagens. */
  nativeLanguage: string;
  /** Avatar do aluno; sem ele, as bolhas mostram as iniciais. */
  userAvatar: string | null;
  /** Nomes do aluno, para as iniciais. */
  userNames: { firstName: string; lastName: string; username: string };
  /** Voz Piper da leitura em voz alta. */
  botVoice: string | null;
}

/**
 * Desenha a lista das mensagens, o indicador de escrita quando se espera pelo
 * bot, e faz o scroll até ao fim a cada mensagem nova.
 */
export const AsideConversation: React.FC<AsideConversationProps> = ({
  events,
  pending,
  typing = false,
  layout,
  onClose,
  onUseSentence,
  nativeLanguage,
  userAvatar,
  userNames,
  botVoice,
}) => {
  const { t } = useTranslation();
  const listRef = useRef<HTMLDivElement>(null);

  // Cada mensagem nova fica à vista no fundo da conversa (só neste contentor).
  useEffect(() => {
    const list = listRef.current;
    if (list) list.scrollTop = list.scrollHeight;
  }, [events.length, pending, typing]);

  // Escape fecha a conversa.
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const frame =
    layout === "panel"
      ? "flex w-[min(40%,28rem)] min-w-[18rem] shrink-0 flex-col overflow-hidden rounded-2xl border border-white/15 bg-[rgba(10,14,26,0.55)] backdrop-blur-xl"
      : "flex max-h-[55%] min-h-[12rem] shrink-0 flex-col overflow-hidden rounded-t-2xl border-t border-white/20 bg-[rgba(10,14,26,0.92)] shadow-[0_-12px_32px_rgba(0,0,0,0.45)] backdrop-blur-xl";

  return (
    <aside aria-labelledby="aside-conversation-title" className={frame}>
      <header className="flex items-center justify-between gap-3 border-b border-white/10 px-4 py-2">
        <h2 id="aside-conversation-title" className="flex items-center gap-2 text-sm font-black text-white">
          <MessageCircleQuestion size={18} aria-hidden="true" className="text-sky-200" />
          {t("asideTitle")}
        </h2>
        <button
          type="button"
          onClick={onClose}
          aria-label={t("asideClose")}
          className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-white/40 bg-white/5 text-white/80 transition-colors hover:bg-white/10 hover:text-white"
        >
          <X size={18} aria-hidden="true" />
        </button>
      </header>
      <div ref={listRef} aria-live="polite" className="custom-scrollbar flex-1 space-y-4 overflow-y-auto px-3 py-4 sm:px-4">
        {events.map((event) => {
          if (event.kind === "moderation") return <ModerationNoticeBox key={event.id} notice={event.moderation} />;
          if (event.kind === "hint") return <LanguageHintBox key={event.id} english={event.english} onUse={onUseSentence} />;
          return (
            <ChatMessage
              key={event.id}
              text={event.text}
              sender={event.kind === "bot" ? "ai" : "user"}
              nativeLanguage={nativeLanguage}
              userAvatar={userAvatar}
              userNames={userNames}
              botVoice={botVoice}
            />
          );
        })}
        {pending && (
          <>
            <ChatMessage
              text={pending}
              sender="user"
              nativeLanguage={nativeLanguage}
              userAvatar={userAvatar}
              userNames={userNames}
              botVoice={botVoice}
            />
            <TypingIndicator />
          </>
        )}
        {!pending && typing && <TypingIndicator />}
      </div>
    </aside>
  );
};

/** Botão que reabre a conversa fechada (\"Perguntas (2)\"), por cima da caixa de texto. */
export const AsideReopenButton: React.FC<{ count: number; onOpen: () => void }> = ({ count, onOpen }) => {
  const { t } = useTranslation();
  return (
    <div className="flex justify-end px-4 pt-2">
      <button
        type="button"
        onClick={onOpen}
        className="flex min-h-11 items-center gap-2 rounded-full border border-sky-200/40 bg-sky-500/10 px-4 text-sm font-bold text-sky-100 transition-colors hover:bg-sky-500/20"
      >
        <MessageCircleQuestion size={16} aria-hidden="true" />
        {t("asideReopen").replace("{count}", String(count))}
      </button>
    </div>
  );
};
