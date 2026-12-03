/**
 * src/components/chat/lesson/script/ScriptNotices.tsx
 *
 * Os dois avisos da app numa conversa (lições, free talk, aula do Practice),
 * sempre na língua da interface:
 * - ModerationNoticeBox: aviso de linguagem ofensiva decidido pelo servidor
 *   (services/moderation/): aviso contado no free talk, aviso simples nas
 *   lições, ou a resposta à 1.ª pergunta sobre o significado de um palavrão;
 * - LanguageHintBox: o aluno escreveu noutra língua — como dizer em inglês,
 *   com o botão que põe a frase na caixa de texto.
 */
import React from "react";
import { Languages, ShieldAlert } from "lucide-react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import type { ModerationNotice } from "../../../../lib/lessonScript";

/** Aviso de linguagem ofensiva, na língua da interface (lições: sem bloqueio). */
export const ModerationNoticeBox: React.FC<{ notice: ModerationNotice }> = ({ notice }) => {
  const { t } = useTranslation();
  const text =
    notice.kind === "meaning"
      ? t("moderationMeaning")
      : notice.limit > 0
        ? t(notice.count >= notice.limit ? "moderationLastWarning" : "moderationWarning")
            .replace("{count}", String(notice.count))
            .replace("{limit}", String(notice.limit))
        : t("moderationLessonWarning");
  // A mensagem ofensiva não chega ao modelo (services/chat/chat.py devolve
  // `status: "moderation"` sem o chamar), por isso o bot não tem turno para
  // retomar a conversa. O convite fica no próprio aviso, como já acontece no
  // `moderationMeaning`, que acaba a mandar voltar à conversa.
  const resume = notice.kind === "meaning" ? null : t("moderationBackToConversation");
  return (
    <div role="status" className="flex items-start gap-3 rounded-2xl border border-amber-200/40 bg-amber-500/10 p-4 text-white">
      <ShieldAlert size={20} aria-hidden="true" className="mt-0.5 shrink-0 text-amber-200" />
      <div className="space-y-1">
        <p className="text-base leading-relaxed">{text}</p>
        {resume && <p className="text-base leading-relaxed text-white/80">{resume}</p>}
      </div>
    </div>
  );
};

/**
 * Sugestões de resposta de um momento aberto: respostas curtas escritas no
 * guião, em botões que põem o texto na caixa para o aluno rever ou enviar.
 *
 * Porquê botões e não uma frase do modelo: a ajuda tem de ser a mesma em todas
 * as sessões. Uma sugestão gerada muda de vez para vez e já chegou ao aluno
 * com erros de gramática. Estas vêm do guião, passam pelo validador e estão
 * cobertas por testes.
 */
export const OpenSuggestions: React.FC<{ suggestions: string[]; onUse: (text: string) => void }> = ({
  suggestions,
  onUse,
}) => {
  const { t } = useTranslation();
  if (!suggestions.length) return null;
  return (
    <div className="space-y-2">
      <p id="script-open-suggestions" className="text-sm font-bold uppercase tracking-wider text-white/70">
        {t("scriptOpenSuggestions")}
      </p>
      <div className="flex flex-wrap gap-2" role="group" aria-labelledby="script-open-suggestions">
        {suggestions.map((text) => (
          <button
            key={text}
            type="button"
            lang="en"
            onClick={() => onUse(text)}
            className="min-h-11 rounded-xl border border-white/40 bg-white/5 px-4 text-base text-white hover:bg-white/10"
          >
            {text}
          </button>
        ))}
      </div>
    </div>
  );
};

/** Pista de voltar ao inglês: como dizer em inglês, com o botão que põe a frase na caixa. */
export const LanguageHintBox: React.FC<{ english: string; onUse?: (text: string) => void }> = ({ english, onUse }) => {
  const { t } = useTranslation();
  return (
    <div role="status" className="space-y-3 rounded-2xl border border-sky-200/40 bg-sky-500/10 p-4 text-white">
      <p className="flex items-start gap-3 text-base leading-relaxed">
        <Languages size={20} aria-hidden="true" className="mt-0.5 shrink-0 text-sky-200" />
        <span>{t("languageHintTryEnglish")}</span>
      </p>
      {english && (
        <div className="flex flex-wrap items-center justify-between gap-3 pl-8">
          <p className="text-base">
            {t("languageHintYouCanSay")}{" "}
            <span lang="en" className="font-bold italic">
              {english}
            </span>
          </p>
          {onUse && (
            <button
              type="button"
              onClick={() => onUse(english)}
              className="min-h-11 rounded-xl border border-white/40 bg-white/5 px-4 text-sm font-black uppercase tracking-wider text-white hover:bg-white/10"
            >
              {t("languageHintUse")}
            </button>
          )}
        </div>
      )}
    </div>
  );
};

