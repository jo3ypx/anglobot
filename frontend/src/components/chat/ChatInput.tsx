/**
 * src/components/chat/ChatInput.tsx
 *
 * Caixa de resposta da lição e do free talk: campo de texto, botão de enviar
 * e resposta por voz (useChatSpeechToText), que acrescenta a transcrição ao
 * campo para o aluno rever antes de enviar. Os erros do microfone e da
 * transcrição abrem um AlertModal.
 */
import React from "react";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { SendHorizontal, Mic, Square, Loader2, Keyboard } from "lucide-react";
import { useChatSpeechToText } from "../../hooks/chat/useChatSpeechToText";
import { AlertModal } from "../common/AlertModal";

/** Props do `ChatInput`. */
interface ChatInputProps {
  /** Texto escrito na caixa. */
  value: string;
  /** Chamado a cada alteração do texto, incluindo a transcrição da voz. */
  onChange: (val: string) => void;
  /** Envia a mensagem; ligado ao botão e ao Enter. */
  onSend: () => void;
  /** Caixa e botões bloqueados (o bot está a responder, ou a lição acabou). */
  disabled?: boolean;
  /** Texto de ajuda do campo; por omissão, "typeYourAnswer" traduzido. */
  placeholder?: string;
}

/**
 * Desenha a caixa, o botão de enviar e o de gravar. O Enter (sem Shift) envia
 * a mensagem quando há texto e a caixa não está bloqueada.
 */
const ChatInput: React.FC<ChatInputProps> = ({
  value,
  onChange,
  onSend,
  disabled = false,
  placeholder,
}) => {
  const { t } = useTranslation();
  /** Texto de ajuda a usar; serve também de rótulo acessível do campo. */
  const resolvedPlaceholder = placeholder ?? t("typeYourAnswer");
  /** Enter sem Shift envia; Shift+Enter deixa escrever noutra linha. */
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey && value.trim() && !disabled) {
      e.preventDefault();
      onSend();
    }
  };

  // Resposta por voz nas lições e no free talk: grava e transcreve
  // (/api/chat/transcribe/) com useChatSpeechToText.
  const {
    isRecording,
    isTranscribing,
    isSupported: micSupported,
    errorKey: micErrorKey,
    clearError: clearMicError,
    toggleRecording,
  } = useChatSpeechToText(value, onChange);

  const micDisabled = disabled || isTranscribing || !micSupported;

  return (
    <div className="pt-6 pb-4">
      <AlertModal
        isOpen={micErrorKey !== null}
        onClose={clearMicError}
        title={t("micErrorTitle")}
        body={micErrorKey ? t(micErrorKey) : ""}
        labelledBy="mic-error-modal-title"
      />
      <div
        className={`relative flex items-center bg-white/10 backdrop-blur-3xl border rounded-[2.5rem] p-2.5 shadow-2xl transition-all ${
          disabled
            ? "opacity-40 border-white/5 pointer-events-none"
            : "chat-input-box border-white/20 focus-within:border-indigo-400/50"
        }`}
      >
        {/* Ícone decorativo do teclado (não é um controlo). */}
        <span aria-hidden="true" className="p-3 text-white/80">
          <Keyboard size={24} strokeWidth={1.5} />
        </span>

        <input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={
            isRecording
              ? t("recordingInProgress")
              : isTranscribing
                ? t("transcribing")
                : resolvedPlaceholder
          }
          disabled={disabled || isRecording || isTranscribing}
          aria-label={resolvedPlaceholder}
          className="flex-1 bg-transparent border-none outline-none text-white placeholder:text-white/80 placeholder:italic px-3 py-3 text-lg disabled:cursor-not-allowed"
        />

        <div className="flex items-center gap-2 pr-1">
          {/* Enviar. */}
          <button
            type="button"
            onClick={onSend}
            aria-label={t("sendMessage")}
            disabled={!value.trim() || disabled || isRecording || isTranscribing}
            className={`w-12 h-12 rounded-full text-white transition-all transform flex items-center justify-center shadow-lg ${
              value.trim() && !disabled && !isRecording && !isTranscribing
                ? "bg-indigo-700 hover:bg-indigo-800 scale-100 opacity-100"
                : "bg-white/5 opacity-20 scale-95 cursor-not-allowed"
            }`}
          >
            <SendHorizontal size={22} strokeWidth={2.5} aria-hidden="true" />
          </button>

          {/* Microfone: grava, transcreve e acrescenta o texto ao campo. */}
          {micSupported && (
            <button
              type="button"
              onClick={toggleRecording}
              disabled={micDisabled}
              title={isRecording ? t("stopRecording") : t("recordVoiceMessage")}
              aria-label={isRecording ? t("stopRecording") : t("recordVoiceMessage")}
              className={`p-3 rounded-full transition-colors ${
                isRecording
                  ? "text-red-300 animate-pulse"
                  : "text-white/80 hover:text-indigo-300"
              }`}
            >
              {isTranscribing ? (
                <Loader2 size={24} strokeWidth={1.5} className="animate-spin" />
              ) : isRecording ? (
                <Square size={22} strokeWidth={1.5} fill="currentColor" />
              ) : (
                <Mic size={24} strokeWidth={1.5} />
              )}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

export default ChatInput;
