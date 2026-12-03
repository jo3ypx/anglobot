/**
 * src/components/chat/free_talk/FreeTalkActions.tsx
 *
 * Barra de acções do modo free-talk — aparece INLINE por baixo
 * da última mensagem do bot, não como barra fixa.
 *
 * Aparece apenas quando:
 *   - É a última mensagem da conversa
 *   - O sender é "ai"
 *   - O modo é free-talk
 */

import React from "react";
import { Lightbulb, Shuffle, Loader2 } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";

/** Props do `FreeTalkBar`. */
interface FreeTalkBarProps {
  /** Respostas sugeridas para a última mensagem do bot. */
  suggestions: string[];
  /** Há um pedido de sugestões a decorrer. */
  suggestionsLoading: boolean;
  /** Temas de conversa propostos. */
  topics: string[];
  /** Há um pedido de temas a decorrer. */
  topicsLoading: boolean;
  /** Lista das sugestões aberta. */
  showSuggestions: boolean;
  /** Lista dos temas aberta. */
  showTopics: boolean;
  /** A conversa foi bloqueada pela moderação; os dois botões ficam inactivos. */
  conversationBlocked: boolean;
  /** Abre ou fecha a lista das sugestões, pedindo-as se ainda não as houver. */
  onSuggestionsClick: () => void;
  /** Abre ou fecha a lista dos temas, pedindo-os se ainda não os houver. */
  onTopicsClick: () => void;
  /** Chamado com a sugestão escolhida, que passa para a caixa de resposta. */
  onSuggestionSelect: (text: string) => void;
  /** Chamado com o tema escolhido, enviado como mensagem. */
  onTopicSelect: (text: string) => void;
}

/**
 * Desenha os dois botões e, por baixo, a lista aberta (sugestões ou temas),
 * com a roda enquanto o respectivo pedido decorre.
 */
const FreeTalkBar: React.FC<FreeTalkBarProps> = ({
  suggestions,
  suggestionsLoading,
  topics,
  topicsLoading,
  showSuggestions,
  showTopics,
  conversationBlocked,
  onSuggestionsClick,
  onTopicsClick,
  onSuggestionSelect,
  onTopicSelect,
}) => {
  const { t } = useTranslation();

  // Numa conversa bloqueada, o ChatInterface abre o modal de saída; aqui só
  // se escondem os botões de sugestões e de tópico.
  if (conversationBlocked) {
    return null;
  }

  return (
    <div className="mt-3 ml-13 space-y-3 animate-in fade-in slide-in-from-bottom-2 duration-300">
      {/* ── Sugestões expandidas ─────────────────────────────────────────── */}
      {/* Sem sugestões utilizáveis o servidor devolve uma lista vazia. Uma
          linha a dizê-lo evita que a tira desapareça em silêncio depois de o
          aluno carregar no botão. */}
      {showSuggestions && !suggestionsLoading && suggestions.length === 0 && (
        <p className="px-1 text-sm italic text-white/80">{t("suggestedRepliesNone")}</p>
      )}
      {showSuggestions && suggestions.length > 0 && (
        <div className="flex flex-col gap-2 animate-in fade-in slide-in-from-bottom-2 duration-300">
          <p className="text-white/80 text-xs font-black uppercase tracking-[0.25em] px-1">
            {t("suggestedRepliesLabel")}
          </p>
          {suggestions.map((s, i) => (
            <button
              key={i}
              onClick={() => onSuggestionSelect(s)}
              className="w-full text-left px-5 py-3 rounded-2xl bg-indigo-500/10 border border-indigo-500/25 hover:bg-indigo-500/20 hover:border-indigo-400/40 text-white/80 hover:text-white text-sm font-medium transition-all active:scale-[0.98] leading-snug"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      {/* ── Tópicos expandidos ───────────────────────────────────────────── */}
      {showTopics && topics.length > 0 && (
        <div className="flex flex-col gap-2 animate-in fade-in slide-in-from-bottom-2 duration-300">
          <p className="text-white/80 text-xs font-black uppercase tracking-[0.25em] px-1">
            {t("changeTopicLabel")}
          </p>
          {topics.map((topic, i) => (
            <button
              key={i}
              onClick={() => onTopicSelect(topic)}
              className="w-full text-left px-5 py-3 rounded-2xl bg-emerald-500/10 border border-emerald-500/25 hover:bg-emerald-500/20 hover:border-emerald-400/40 text-white/80 hover:text-white text-sm font-medium transition-all active:scale-[0.98] leading-snug"
            >
              💬 {topic}
            </button>
          ))}
        </div>
      )}

      {/* ── Botões principais ────────────────────────────────────────────── */}
      <div className="flex gap-2">
        {/* Suggested replies */}
        <button
          onClick={onSuggestionsClick}
          disabled={suggestionsLoading}
          className={`min-h-11 min-w-11 flex items-center gap-2 px-4 py-2.5 rounded-2xl border text-xs font-black uppercase tracking-widest transition-all active:scale-95 disabled:opacity-50 ${
            showSuggestions
              ? "bg-indigo-500/20 border-indigo-400/40 text-indigo-200"
              : "bg-white/5 border-white/40 text-white/80 hover:text-white hover:bg-white/10 hover:border-white/40"
          }`}
        >
          {suggestionsLoading ? (
            <Loader2 size={14} className="animate-spin" />
          ) : (
            <Lightbulb size={14} />
          )}
          <span>{t("suggestedReplies")}</span>
        </button>

        {/* Change topic */}
        <button
          onClick={onTopicsClick}
          disabled={topicsLoading}
          className={`min-h-11 min-w-11 flex items-center gap-2 px-4 py-2.5 rounded-2xl border text-xs font-black uppercase tracking-widest transition-all active:scale-95 disabled:opacity-50 ${
            showTopics
              ? "bg-emerald-500/20 border-emerald-400/40 text-emerald-200"
              : "bg-white/5 border-white/40 text-white/80 hover:text-white hover:bg-white/10 hover:border-white/40"
          }`}
        >
          {topicsLoading ? (
            <Loader2 size={14} className="animate-spin" />
          ) : (
            <Shuffle size={14} />
          )}
          <span>{t("changeTopic")}</span>
        </button>
      </div>
    </div>
  );
};

export default FreeTalkBar;
