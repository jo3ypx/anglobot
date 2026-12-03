/**
 * src/components/chat/ChatInputFooter.tsx
 *
 * Rodapé do chat na lição, no free talk e na aula de exercícios do Practice:
 * a caixa de texto.
 */
import React from "react";
import ChatInput from "./ChatInput";

/** O que o rodapé precisa para desenhar e controlar a caixa de texto. */
interface ChatInputFooterProps {
  /** Texto escrito na caixa. */
  inputText: string;
  /** Chamado a cada alteração do texto escrito. */
  onInputChange: (value: string) => void;
  /** Envia o texto escrito. */
  onSend: () => void;
  /** true desactiva a caixa de texto. */
  inputDisabled: boolean;
  /** Texto da caixa vazia; sem ele, o da ChatInput ("Type your answer…"). */
  placeholder?: string;
}

/**
 * Faixa fixa no fundo do chat, com uma linha de separação por cima, que
 * envolve a ChatInput. Não guarda estado: o texto e o envio vêm de fora.
 */
export const ChatInputFooter: React.FC<ChatInputFooterProps> = ({
  inputText,
  onInputChange,
  onSend,
  inputDisabled,
  placeholder,
}) => (
  <div className="shrink-0 border-t border-white/5">
    <div className="px-4 pb-4 pt-2">
      <ChatInput
        value={inputText}
        onChange={onInputChange}
        onSend={onSend}
        disabled={inputDisabled}
        placeholder={placeholder}
      />
    </div>
  </div>
);
