/**
 * src/components/chat/assessment/shared/exercises/EmailWindow.tsx
 *
 * Janela de email usada pelos exercícios que mostram um email de origem: o
 * Writing do exame e do Progress Check (GuidedEmail) e o reading do banco do
 * Practice.
 *
 * `from` e `to` são opcionais; o corpo aceita `**negrito**` e respeita as
 * quebras de linha.
 */
import React from "react";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";
import { renderBold } from "../../utils/markdown";

/** Props do `EmailWindow`. */
interface EmailWindowProps {
  /** Remetente; sem ele a linha "De" não é desenhada. */
  from?: string;
  /** Destinatário; sem ele a linha "Para" não é desenhada. */
  to?: string;
  /** Assunto; sem ele a linha do assunto não é desenhada. */
  subject?: string;
  /** Corpo do email, com `**negrito**` e quebras de linha respeitadas. */
  text: string;
  /** Corpo já desenhado por quem usa o componente (ex.: parágrafos separados). */
  children?: React.ReactNode;
}

/**
 * Desenha a moldura da janela, as linhas de cabeçalho que vierem preenchidas e
 * o corpo — o de `children`, se for dado, senão o texto de `text`.
 */
export const EmailWindow: React.FC<EmailWindowProps> = ({ from, to, subject, text, children }) => {
  const { t } = useTranslation();
  /** Uma linha do cabeçalho: o rótulo à esquerda e o valor num marcador. */
  const field = (label: string, value: string) => (
    <div className="flex items-center gap-2">
      <span className="w-14 shrink-0 text-xs text-white/80">{label}</span>
      <span className="rounded-full bg-indigo-700 px-2.5 py-0.5 text-sm text-white">{value}</span>
    </div>
  );

  return (
    <div className="overflow-hidden rounded-xl border border-indigo-400/30 shadow-xl">
      <div className="flex items-center gap-1.5 border-b border-indigo-400/30 bg-indigo-500/20 px-3 py-2">
        <span className="h-2.5 w-2.5 rounded-full bg-red-400/70" />
        <span className="h-2.5 w-2.5 rounded-full bg-amber-400/70" />
        <span className="h-2.5 w-2.5 rounded-full bg-emerald-400/70" />
        <span className="ml-2 text-xs font-semibold text-white/80">{t("mailWindowLabel")}</span>
      </div>
      <div className="bg-indigo-500/20">
        {(from || to || subject) && (
          <div className="space-y-1 border-b border-indigo-400/40 px-4 py-2.5">
            {to ? field(t("emailToLabel"), to) : null}
            {from ? field(t("emailFromLabel"), from) : null}
            {subject ? (
              <div className="flex items-center gap-2">
                <span className="w-14 shrink-0 text-xs text-white/80">{t("emailSubjectLabel")}</span>
                <span className="text-sm font-semibold text-white/90">{subject}</span>
              </div>
            ) : null}
          </div>
        )}
        <div className="px-4 py-3">
          {children ?? (
            <p lang="en" className="whitespace-pre-wrap text-lg leading-relaxed text-white/90">
              {renderBold(text)}
            </p>
          )}
        </div>
      </div>
    </div>
  );
};
