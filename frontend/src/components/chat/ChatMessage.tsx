/**
 * src/components/chat/ChatMessage.tsx
 *
 * Uma mensagem do chat (bot ou aluno): avatar, texto em markdown e botões de
 * leitura em voz alta, leitura lenta e tradução (/api/translate/).
 */
import React, { useState } from "react";
import type { ChatSender } from "../../types";
import ReactMarkdown from "react-markdown";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { Volume2, Turtle, Languages } from "lucide-react";
import botAvatar from "../../assets/anglobot_avatar.png";
import { speak, stopSpeech } from "../../lib/tts";
import { useAuthFetch } from "../../hooks/auth/useAuthFetch";
import { UserAvatar } from "../common/UserAvatar";

// O markdown das mensagens usa MARKDOWN_COMPONENTS (negrito a indigo).
import { MARKDOWN_COMPONENTS } from "./markdownComponents";

/* ─── PROPS ─────────────────────────────────────────────────────────────────── */

/** Props do `ChatMessage`: o conteúdo da mensagem e o que a rodeia. */
interface ChatMessageProps {
  /** Texto da mensagem, desenhado como markdown. */
  text: string;
  /** Quem a escreveu; decide o lado, a cor e o avatar da bolha. */
  sender: ChatSender;
  /** Esconde só o botão de traduzir. */
  disableTranslation?: boolean;
  /** Língua para a tradução da mensagem (ex.: "pt-PT", "es"). */
  nativeLanguage?: string;
  /** URL do avatar do utilizador; sem avatar, mostra as iniciais de `userNames`. */
  userAvatar?: string | null;
  /** Nomes do utilizador para as iniciais. */
  userNames?: { firstName: string; lastName: string; username: string };
  /** Voz Piper da leitura em voz alta (ex.: "en-GB-female-1"). */
  botVoice?: string | null;
  /** Esconde os botões de leitura, leitura lenta e tradução. */
  hideActions?: boolean;
}

/* ─── COMPONENT ─────────────────────────────────────────────────────────────── */

/**
 * Desenha a bolha da mensagem com o avatar de quem fala e, no bot, os botões
 * de ler em voz alta, ler devagar e traduzir.
 */
const ChatMessage: React.FC<ChatMessageProps> = ({
  text,
  sender,
  disableTranslation = false,
  nativeLanguage = "pt-PT",
  userAvatar = null,
  userNames,
  botVoice = null,
  hideActions = false,
}) => {
  const { t } = useTranslation();
  const authFetch = useAuthFetch();
  const isAI = sender === "ai";

  const [isTranslated, setIsTranslated] = useState(false);
  const [translatedText, setTranslatedText] = useState<string>("");
  const [isTranslating, setIsTranslating] = useState(false);

  const aiAvatar = botAvatar;

  /* ─── TTS ────────────────────────────────────────────────────────────────── */
  const [isSpeaking, setIsSpeaking] = useState(false);

  const handleTTS = async (slow: boolean) => {
    if (isSpeaking) {
      stopSpeech();
      setIsSpeaking(false);
      return;
    }

    if (!botVoice) return;

    setIsSpeaking(true);
    await speak(text, {
      voiceId: botVoice,
      slow,
      onEnd: () => setIsSpeaking(false),
      authFetch,
    });
  };

  /* ─── TRANSLATION ────────────────────────────────────────────────────────── */
  const handleTranslationToggle = async () => {
    if (isTranslated) {
      setIsTranslated(false);
      return;
    }
    if (translatedText) {
      setIsTranslated(true);
      return;
    }

    setIsTranslating(true);
    try {
      const response = await authFetch("/api/translate/", {
        method: "POST",
        json: {
          text: text,
          target_language: nativeLanguage,
        },
      });
      if (response.ok) {
        const data = await response.json();
        setTranslatedText(
          data.translatedText?.trim() ?? t("translationUnavailable"),
        );
      } else {
        setTranslatedText(t("translationUnavailable"));
      }
      setIsTranslated(true);
    } catch {
      setTranslatedText(t("translationError"));
      setIsTranslated(true);
    } finally {
      setIsTranslating(false);
    }
  };

  /* ─── RENDER ─────────────────────────────────────────────────────────────── */

  return (
    <div
      className={`flex w-full mb-8 animate-in fade-in duration-500 gap-3 ${
        isAI
          ? "flex-row justify-start slide-in-from-left-6"
          : "flex-row-reverse justify-start slide-in-from-right-6"
      }`}
    >
      {/* Avatar */}
      <div className="flex-shrink-0">
        <div
          className={`w-10 h-10 rounded-full border-2 overflow-hidden shadow-lg ${
            isAI
              ? "border-indigo-400/50 bg-indigo-900/20"
              : "border-white/20 bg-white/10"
          }`}
        >
          {isAI ? (
            <img
              src={aiAvatar}
              alt="AngloBot"
              className="w-full h-full object-cover"
            />
          ) : (
            <UserAvatar
              src={userAvatar}
              firstName={userNames?.firstName}
              lastName={userNames?.lastName}
              username={userNames?.username}
              alt={t("userAvatarAlt")}
            />
          )}
        </div>
      </div>

      {/* Bolha da mensagem: fundo translúcido. */}
      <div
        className={`relative max-w-[80%] rounded-3xl shadow-2xl border transition-all duration-300 hover:shadow-indigo-500/10 overflow-hidden ${
          isAI
            ? "bg-[rgba(10,14,26,0.55)] backdrop-blur-xl border-white/15 rounded-tl-none text-white/90"
            : "bg-indigo-700 border-indigo-400/40 rounded-tr-none text-white"
        }`}
      >
        <div className="flex flex-col p-5">
          {/* Texto da mensagem em markdown. Os selectores [&_ul], [&_ol] e
              [&_li] repõem marcadores e indentação das listas, que o
              preflight do Tailwind remove (o plugin de tipografia não está
              instalado). */}
          <div className="text-lg md:text-xl font-medium leading-relaxed [&_ul]:list-disc [&_ul]:pl-5 [&_ul]:my-2 [&_ol]:list-decimal [&_ol]:pl-5 [&_ol]:my-2 [&_li]:mb-1 [&_li]:leading-relaxed [&_p]:text-left">
            <ReactMarkdown components={MARKDOWN_COMPONENTS}>
              {text}
            </ReactMarkdown>
          </div>

          {isTranslated && translatedText && (
            <div className="animate-in fade-in duration-300 text-white/80 text-base md:text-lg border-t border-white/10 mt-3 pt-3 italic font-normal [&_ul]:list-disc [&_ul]:pl-5 [&_ul]:my-2 [&_ol]:list-decimal [&_ol]:pl-5 [&_ol]:my-2 [&_li]:mb-1">
              <ReactMarkdown components={MARKDOWN_COMPONENTS}>
                {translatedText}
              </ReactMarkdown>
            </div>
          )}

          {isTranslating && (
            <div className="text-xs text-white/80 mt-2 animate-pulse">
              {t("translatingText")}
            </div>
          )}
        </div>

        {/* Botões de leitura em voz alta, leitura lenta e tradução, nas
            mensagens do bot e do utilizador. */}
        {!hideActions && (
          <div className="flex flex-wrap items-center gap-x-4 px-5 pb-2 pt-1 border-t border-white/15">
            {/* Os três botões mostram sempre o texto ao lado do ícone. */}
            <button
              onClick={() => handleTTS(false)}
              className={`min-h-11 transition-colors flex items-center gap-1.5 ${
                isSpeaking ? "text-indigo-300 animate-pulse" : "text-white hover:text-indigo-300"
              }`}
              title={isSpeaking ? t("stopReadingAloud") : t("readAloud")}
              aria-pressed={isSpeaking}
            >
              <Volume2 size={16} />
              <span className="text-xs font-bold">
                {isSpeaking ? t("stopReadingAloud") : t("readAloud")}
              </span>
            </button>
            <button
              onClick={() => handleTTS(true)}
              className="text-white hover:text-indigo-300 min-h-11 transition-colors flex items-center gap-1.5"
              title={t("slowRead")}
            >
              <Turtle size={16} />
              <span className="text-xs font-bold">{t("slowRead")}</span>
            </button>
            <button
              onClick={handleTranslationToggle}
              disabled={disableTranslation}
              className={`min-h-11 transition-colors flex items-center gap-1.5 ${
                disableTranslation
                  ? "text-white/80 cursor-not-allowed"
                  : isTranslated
                    ? "text-indigo-300 font-bold"
                    : "text-white hover:text-indigo-300"
              }`}
              title={
                disableTranslation
                  ? t("translationDisabledDuringAssessment")
                  : t("showHideTranslation")
              }
            >
              <Languages size={16} />
              <span className="text-xs font-bold">
                {disableTranslation
                  ? "🔒"
                  : isTranslated
                    ? t("hideTranslation")
                    : t("translateMessage")}
              </span>
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default ChatMessage;
