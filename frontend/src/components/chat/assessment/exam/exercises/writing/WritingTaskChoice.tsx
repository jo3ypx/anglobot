// src/components/chat/assessment/exam/exercises/writing/WritingTaskChoice.tsx
//
// Writing do exame com escolha de tarefa: opções 1-3 soltas e um grupo 4 (4a/4b)
// de que só se responde a uma. Cada opção mostra o tipo de texto, a rubrica e,
// quando existem, uma citação, uma frase de abertura obrigatória, um email ou um
// aviso; a caixa de escrita aparece por baixo da opção escolhida.

import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { Mail, Pin } from "lucide-react";
import { renderBold } from "../../../utils/markdown";
import type { ExamExerciseViewProps } from "../../exerciseProps";

// Chaves das respostas, prefixadas com exercise_number para não colidirem com
// outro writing_task_choice no mesmo módulo:
// answers["{exercise_number}-choice_option"]: key da opção escolhida ("1", "2",
// "3", "4a", "4b");
// answers["{exercise_number}-{key}-choice_response"]: texto escrito para cada
// opção (ver optResponseKey).
const WRITING_CHOICE_OPTION_SUFFIX = "choice_option";
/** Sufixo da chave onde fica o texto escrito para cada opção. */
const WRITING_CHOICE_RESPONSE_SUFFIX = "choice_response";

/** Chaves de tradução por tipo de escrita: nome do tipo, rótulo e placeholder da caixa. */
const WRITING_TYPE_KEYS: Record<string, { type: string; label: string; placeholder: string }> = {
  essay: { type: "writingTypeEssay", label: "yourEssayLabel", placeholder: "writeYourEssayPlaceholder" },
  article: { type: "writingTypeArticle", label: "yourArticleLabel", placeholder: "writeYourArticlePlaceholder" },
  letter: { type: "writingTypeLetter", label: "yourLetterLabel", placeholder: "writeYourLetterPlaceholder" },
  letter_of_application: {
    type: "writingTypeLetterOfApplication",
    label: "yourLetterOfApplicationLabel",
    placeholder: "writeYourLetterOfApplicationPlaceholder",
  },
  report: { type: "writingTypeReport", label: "yourReportLabel", placeholder: "writeYourReportPlaceholder" },
  review: { type: "writingTypeReview", label: "yourReviewLabel", placeholder: "writeYourReviewPlaceholder" },
  email: { type: "writingTypeEmail", label: "yourEmailLabel", placeholder: "writeYourEmailPlaceholder" },
};

/** Cores do badge do tipo de texto de cada opção. */
const WRITING_TYPE_COLORS: Record<string, string> = {
  essay: "bg-violet-500/15 border-violet-500/30 text-violet-200",
  article: "bg-emerald-500/15 border-emerald-500/30 text-emerald-200",
  letter: "bg-blue-500/15 border-blue-500/30 text-blue-200",
  letter_of_application: "bg-blue-500/15 border-blue-500/30 text-blue-200",
  report: "bg-amber-500/15 border-amber-500/30 text-amber-200",
  review: "bg-pink-500/15 border-pink-500/30 text-pink-200",
  // Indigo, a cor das janelas de Mail (GuidedEmail, EmailWithNotes).
  email: "bg-indigo-500/15 border-indigo-500/30 text-indigo-200",
};

// Cor do pin e da moldura do aviso afixado (ver renderOption): a mesma família
// de cor do badge do tipo, como borda.
const WRITING_TYPE_BORDER_COLORS: Record<string, string> = {
  essay: "border-violet-400/40",
  article: "border-emerald-400/40",
  letter: "border-blue-400/40",
  letter_of_application: "border-blue-400/40",
  report: "border-amber-400/40",
  review: "border-pink-400/40",
};

/** Uma opção de tarefa, como vem no `content` do exercício. */
interface WritingOption {
  /** Identificador da opção ("1", "2", "3", "4a", "4b"). */
  key: string;
  /** Tipo de texto pedido ("essay", "article", "email", …). */
  type: string;
  /** Enunciado da tarefa. */
  rubric: string;
  /** Texto de apoio (um email ou um aviso a comentar); null quando não há. */
  set_text: string | null;
  /** Instruções comuns ao grupo de opções; null fora de um grupo. */
  group_instructions: string | null;
  /** Rótulo da fonte citada, em maiúsculas por cima do excerto; null quando não há. */
  quote_title: string | null;
  /** Título do excerto, centrado entre o rótulo e o texto; null quando não há. */
  quote_heading: string | null;
  /**
   * Corpo do excerto que a rubrica manda comentar: nas opções do tipo "email"
   * vai numa janela de mail, nas outras num aviso afixado; null quando não há.
   */
  quote_text: string | null;
  // Frase com que a história tem de começar (opção "story").
  story_opening: string | null;
}

/**
 * Desenha as opções de tarefa — as soltas e o grupo de que só se responde a
 * uma — e, por baixo da escolhida, a caixa de escrita com o rótulo e o texto
 * de exemplo do tipo dessa opção.
 */
export const WritingTaskChoice: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  const content = exercise.content as {
    word_count: string;
    options: WritingOption[];
  };

  const optionKey = `${exercise.exercise_number}-${WRITING_CHOICE_OPTION_SUFFIX}`;

  const selectedKey = answers[optionKey] ?? null;

  const mainOptions = (content.options ?? []).filter((o) => !o.key.match(/^4/));
  const group4Options = (content.options ?? []).filter((o) =>
    o.key.match(/^4/),
  );
  // Instrução do grupo 4, só a do conteúdo: a interface não acrescenta
  // instruções próprias (as instruções ficam no enunciado). Cada opção tem a sua
  // caixa de escrita, por isso não se pede para identificar a opção no início
  // da resposta.
  const group4Instructions = group4Options[0]?.group_instructions ?? null;

  // A caixa de escrita aparece logo a seguir à opção seleccionada, dentro de
  // renderOption.
  const renderOption = (opt: WritingOption) => {
    const isSelected = selectedKey === opt.key;
    const typeKeys = WRITING_TYPE_KEYS[opt.type];
    // Cada opção guarda o seu texto numa chave própria (com opt.key): trocar de
    // opção e voltar não perde o que já foi escrito.
    const optResponseKey = `${exercise.exercise_number}-${opt.key}-${WRITING_CHOICE_RESPONSE_SUFFIX}`;
    const optWordCount = (answers[optResponseKey] ?? "")
      .trim()
      .split(/\s+/)
      .filter(Boolean).length;
    const colorClass =
      WRITING_TYPE_COLORS[opt.type] ??
      "bg-white/5 border-white/15 text-white/80";
    return (
      <div key={opt.key} className="space-y-2">
        <button
          onClick={() => onSelect(optionKey, opt.key)}
          className={`w-full text-left p-5 rounded-2xl border transition-all active:scale-[0.99] space-y-2 ${
            isSelected
              ? "bg-indigo-500/15 border-indigo-400/50"
              : "bg-white/3 border-white/40 hover:bg-white/6 hover:border-white/40"
          }`}
        >
          <div className="flex items-center gap-3">
            <span
              className={`px-2.5 py-1 rounded-xl border text-xs font-black uppercase tracking-widest ${colorClass}`}
            >
              {typeKeys ? t(typeKeys.type) : opt.type}
            </span>
            <span className="label-eyebrow">
              {t("optionLabel").replace("{key}", opt.key.toUpperCase())}
            </span>
            {opt.set_text && (
              // Só o título marcado com *asteriscos* fica em itálico
              // (renderBold); os nomes antes do título não.
              <span className="text-amber-200 text-xs font-bold truncate max-w-xs">
                {renderBold(opt.set_text)}
              </span>
            )}
            {isSelected && (
              <span className="ml-auto text-indigo-300 text-xs font-black uppercase tracking-widest">
                {t("optionSelected")}
              </span>
            )}
          </div>
          <p className="text-white/90 text-lg leading-relaxed">
            {renderBold(opt.rubric)}
          </p>
          {opt.type === "email" && opt.quote_text && (
            // Opção do tipo email: a mesma janela de Mail do GuidedEmail e do
            // EmailWithNotes.
            <div className="rounded-xl overflow-hidden border border-indigo-400/30 shadow-xl">
              <div className="bg-indigo-500/20 px-3 py-2 flex items-center gap-1.5 border-b border-indigo-400/30">
                <span className="w-2.5 h-2.5 rounded-full bg-red-400/70" />
                <span className="w-2.5 h-2.5 rounded-full bg-amber-400/70" />
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-400/70" />
                <Mail className="w-3.5 h-3.5 text-white/80 ml-2" />
                <span className="text-white/80 text-xs font-semibold">{t("mailWindowLabel")}</span>
              </div>
              <div className="bg-indigo-500/20 px-4 py-3">
                <p className="text-white/90 text-base leading-relaxed whitespace-pre-wrap">
                  {opt.quote_text}
                </p>
              </div>
            </div>
          )}
          {opt.type !== "email" && opt.quote_text && (
            // Restantes tipos: aviso afixado num quadro, com o pin e a moldura
            // na cor do tipo.
            <div
              className={`relative mt-3 p-4 pt-5 rounded-lg bg-white/5 border-2 border-dashed space-y-2 ${
                WRITING_TYPE_BORDER_COLORS[opt.type] ?? "border-white/20"
              }`}
            >
              <div
                className={`absolute -top-2.5 left-1/2 -translate-x-1/2 w-5 h-5 rounded-full flex items-center justify-center bg-black/60 border ${
                  WRITING_TYPE_BORDER_COLORS[opt.type] ?? "border-white/20"
                }`}
              >
                <Pin className="w-3 h-3 text-white/80" />
              </div>
              {opt.quote_title && (
                <p
                  className={`text-xs font-black uppercase tracking-widest ${colorClass.split(" ").find((c) => c.startsWith("text-")) ?? "text-white/80"}`}
                >
                  {opt.quote_title}
                </p>
              )}
              {opt.quote_heading && (
                <p className="text-white font-black text-lg text-center">
                  {opt.quote_heading}
                </p>
              )}
              <p className="text-white/80 text-base italic leading-relaxed">
                {opt.quote_text}
              </p>
            </div>
          )}
          {opt.story_opening && (
            <div className="p-4 rounded-xl bg-indigo-500/10 border border-indigo-400/30 space-y-1">
              <p className="text-white/90 text-base italic leading-relaxed">
                "{opt.story_opening}"
              </p>
            </div>
          )}
        </button>

        {isSelected && (
          <div className="space-y-2 animate-in fade-in slide-in-from-top-2 duration-300 pl-1">
            <p className="label-eyebrow">
              {typeKeys ? t(typeKeys.label) : t("writingAnswerLabel")}
            </p>
            <textarea
              value={answers[optResponseKey] ?? ""}
              onChange={(e) => onSelect(optResponseKey, e.target.value)}
              placeholder={typeKeys ? t(typeKeys.placeholder) : t("writeYourAnswerPlaceholder")}
              aria-label={typeKeys ? t(typeKeys.label) : t("writingAnswerLabel")}
              rows={14}
              className="form-textarea"
            />
            <p className="text-indigo-300 text-sm font-bold text-right">
              {t("wordCount").replace("{count}", String(optWordCount))}
            </p>
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="space-y-6">
      {/* O limite de palavras já vem completo do conteúdo (ex.: "240-280
          words in total"); não se acrescenta texto. */}
      {content.word_count && (
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-amber-500/15 border border-amber-500/30 text-amber-200 text-xs font-black uppercase tracking-widest">
          ✍️ {content.word_count}
        </div>
      )}

      {/* Options 1–3 */}
      <div className="space-y-3">{mainOptions.map(renderOption)}</div>

      {/* Option 4 group */}
      {group4Options.length > 0 && (
        <div className="space-y-3">
          {group4Instructions && (
            <p className="text-white/90 text-sm leading-relaxed px-1 italic font-medium">
              {renderBold(group4Instructions)}
            </p>
          )}
          {group4Options.map(renderOption)}
        </div>
      )}
    </div>
  );
};
