/**
 * src/components/common/reference/TextTools.tsx
 *
 * Ler em voz alta, ler mais devagar e traduzir — os mesmos três botões que uma
 * mensagem do chat tem (ChatMessage.tsx), para um texto que não é uma mensagem:
 * a transcrição de um listening ou o texto de um reading, no modal "Conteúdo da
 * lição" do roadmap.
 *
 * A voz é a do bot da variante (SpeechVoiceContext) e a língua da tradução é a
 * da interface, como nas mensagens. A tradução aparece por baixo do original, e
 * não no lugar dele: aqui o aluno está a estudar o inglês, não a substituí-lo.
 *
 * Sair do modal cala o TTS (a fala não fica a tocar por cima do resto da app).
 */
import React, { useContext, useEffect, useState } from "react";
import { Languages, Loader2, Turtle, Volume2 } from "lucide-react";
import { useAuthFetch } from "../../../hooks/auth/useAuthFetch";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { getActiveLanguage } from "../../../i18n/language";
import { speak, stopSpeech } from "../../../lib/tts";
import { SpeechVoiceContext } from "../../../lib/speechVoice";
import { useLearnerSettings } from "../../../hooks/dashboard/practice/useLearnerSettings";

/** Classes comuns aos três botões, para ficarem todos com o mesmo aspecto. */
const TOOL_BUTTON =
  "flex min-h-11 items-center gap-1.5 text-xs font-bold transition-colors disabled:cursor-not-allowed disabled:opacity-60";

/**
 * Desenha os três botões e, por baixo, a tradução quando está visível.
 *
 * @param text Texto sobre o qual os três botões actuam.
 */
export const TextTools: React.FC<{ text: string }> = ({ text }) => {
  const { t } = useTranslation();
  const authFetch = useAuthFetch();
  /** Língua materna da conta: o destino da tradução. */
  const { nativeLanguage } = useLearnerSettings();
  /** Id da voz do bot da variante da conta. */
  const voiceId = useContext(SpeechVoiceContext);
  /** O TTS está a ler — o primeiro botão passa a "parar". */
  const [isSpeaking, setIsSpeaking] = useState(false);
  /** Tradução já recebida; guardada para não se pedir duas vezes o mesmo texto. */
  const [translation, setTranslation] = useState("");
  /** Tradução visível por baixo do original. */
  const [showTranslation, setShowTranslation] = useState(false);
  /** Há um pedido de tradução a decorrer. */
  const [isTranslating, setIsTranslating] = useState(false);

  // Desmontar (sair do modal) cala a leitura em curso.
  useEffect(() => () => stopSpeech(), []);

  /**
   * Lê o texto em voz alta, ou pára a leitura em curso.
   *
   * @param slow Ler mais devagar (botão da tartaruga).
   */
  const handleTTS = async (slow: boolean) => {
    if (isSpeaking) {
      stopSpeech();
      setIsSpeaking(false);
      return;
    }
    if (!voiceId) return;
    setIsSpeaking(true);
    await speak(text, { voiceId, slow, onEnd: () => setIsSpeaking(false), authFetch });
  };

  /**
   * Mostra ou esconde a tradução. Só a pede ao servidor
   * (POST /api/translate/) na primeira vez; depois reaproveita a que tem.
   */
  const handleTranslate = async () => {
    if (showTranslation) {
      setShowTranslation(false);
      return;
    }
    if (translation) {
      setShowTranslation(true);
      return;
    }
    setIsTranslating(true);
    try {
      const res = await authFetch("/api/translate/", {
        method: "POST",
        // A língua materna da conta, como no chat, e não a língua da
        // interface: com a interface em inglês, o `getActiveLanguage()` devolve
        // "en-GB"/"en-US", que o Argos não aceita como destino — o servidor
        // registava "Unsupported target language" e devolvia o texto original,
        // e o aluno via o inglês outra vez por baixo do inglês. Só se cai na
        // língua da interface se o perfil ainda não tiver chegado.
        json: { text, target_language: nativeLanguage || getActiveLanguage() },
      });
      const data: { translatedText?: unknown } | null = res.ok ? await res.json() : null;
      setTranslation(
        typeof data?.translatedText === "string" && data.translatedText.trim()
          ? data.translatedText
          : t("translationUnavailable"),
      );
      setShowTranslation(true);
    } catch {
      setTranslation(t("translationError"));
      setShowTranslation(true);
    } finally {
      setIsTranslating(false);
    }
  };

  return (
    <div>
      <div className="flex flex-wrap items-center gap-4">
        <button
          type="button"
          onClick={() => handleTTS(false)}
          className={`${TOOL_BUTTON} text-white hover:text-indigo-300`}
          aria-pressed={isSpeaking}
        >
          <Volume2 size={16} aria-hidden="true" />
          <span>{isSpeaking ? t("stopReadingAloud") : t("readAloud")}</span>
        </button>
        <button
          type="button"
          onClick={() => handleTTS(true)}
          className={`${TOOL_BUTTON} text-white hover:text-indigo-300`}
        >
          <Turtle size={16} aria-hidden="true" />
          <span>{t("slowRead")}</span>
        </button>
        <button
          type="button"
          onClick={handleTranslate}
          disabled={isTranslating}
          aria-pressed={showTranslation}
          className={`${TOOL_BUTTON} ${showTranslation ? "font-bold text-indigo-300" : "text-white hover:text-indigo-300"}`}
        >
          {isTranslating ? (
            <Loader2 size={16} className="animate-spin" aria-hidden="true" />
          ) : (
            <Languages size={16} aria-hidden="true" />
          )}
          <span>{showTranslation ? t("hideTranslation") : t("translateMessage")}</span>
        </button>
      </div>

      {showTranslation && translation && (
        <p
          lang={getActiveLanguage()}
          className="mt-3 whitespace-pre-line border-l-2 border-indigo-300/50 pl-3 text-sm italic text-white/90"
        >
          {translation}
        </p>
      )}
    </div>
  );
};
