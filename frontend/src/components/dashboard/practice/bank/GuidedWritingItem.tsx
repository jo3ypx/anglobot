/**
 * src/components/dashboard/practice/bank/GuidedWritingItem.tsx
 *
 * Writing guiado do banco do Practice (`guided_writing`): texto de apoio ao
 * lado (um artigo, uma carta, ou uma ficha pessoal com o perfil, desenhados
 * como no livro), tarefa com os tópicos ou com a ficha que dá os dados, caixa
 * de escrita e feedback formativo
 * (critérios reais, sem nota, com as citações verificadas no
 * servidor). Depois do feedback, o aluno pode reescrever uma vez; a resposta
 * possível da chave, quando existe, só aparece no fim.
 *
 * Com um post de fórum (forum_post), o aluno responde num comentário, como no
 * livro: o campo do comentário do post é a caixa de escrita e o botão "Post
 * comment" entrega o texto; o comentário fica publicado por baixo do post e o
 * feedback aparece a seguir. "Edit comment" reabre o campo e "Update
 * comment" entrega a reescrita. Os botões ficam em inglês, como o fórum, com
 * uma descrição na língua da interface. O modelo é outro comentário, com o
 * título do post a que responde, e a resposta possível aparece no fim como
 * comentário publicado. O contador mostra frases e palavras, contadas como no
 * backend.
 *
 * Uma tarefa que responde a um excerto (task_text: "You have read the
 * following in a national newspaper...") mostra-o num cartão de citação logo a
 * seguir ao enunciado da tarefa.
 *
 * Numa lição com guião, `feedbackRequest` troca o endpoint do Practice pela
 * acção "writing" do motor das lições, `model` substitui o texto modelo (o chat
 * do grupo), `initial` repõe o texto e o feedback quando o aluno volta ao step,
 * e `finalActions` ("Continuar") aparece logo depois do 1.º feedback, ao lado
 * de "Reescrever" — a reescrita é opcional.
 */
import React, { useState } from "react";
import { useAuthFetch } from "../../../../hooks/auth/useAuthFetch";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import { countSentences, countWords, type BankExercise, type WritingFeedback } from "../../../../lib/practiceBank";
import { getUserInitials } from "../../../../lib/userInitials";
import { renderBold } from "../../../chat/assessment/utils/markdown";
import { ReferenceSplit } from "../../../chat/assessment/shared/ui/ReferenceSplit";
import { FactFile, ProfileCard } from "./FactFile";
import { WritingFeedbackView } from "../../../common/reference/WritingFeedbackView";
import { LetterCard } from "./LetterCard";
import { Avatar, ForumComment, ForumPost } from "./ForumPost";
import { AlertModal } from "../../../common/AlertModal";
import { getActiveLanguage } from "../../../../i18n/language";

/** Props do `GuidedWritingItem`. */
interface GuidedWritingItemProps {
  /** O exercício de escrita, com a tarefa, as notas e o texto modelo. */
  exercise: BankExercise;
  /** Variante do inglês da conta. */
  variant: "UK" | "US";
  /** Avança para o exercício seguinte. */
  onNext?: () => void;
  /** Recua para o exercício anterior. */
  onBack?: () => void;
  /** A reescrita teve feedback: o writing acabou. */
  onFinished?: () => void;
  /** Avatar e nomes do aluno, para o comentário publicado num fórum. */
  learner?: { avatar: string | null; names: { firstName: string; lastName: string; username: string } };
  /** Feedback por outro caminho que não o banco (lição com guião). */
  feedbackRequest?: (text: string, stage: "first" | "rewrite") => Promise<WritingFeedback>;
  /** Texto modelo no lugar do que vem de content.source. */
  model?: React.ReactNode;
  /** Texto e feedback já dados (a lição foi retomada). */
  initial?: { text: string; feedback: WritingFeedback } | null;
  /** Botões do fim (na lição: "Continuar"), já depois do 1.º feedback. */
  finalActions?: React.ReactNode;
}

/**
 * Desenha a tarefa e o texto de apoio de um lado e o campo de escrita do
 * outro. Entregue o texto, mostra o feedback e deixa reescrever uma vez; a
 * reescrita fecha o exercício.
 */
export const GuidedWritingItem: React.FC<GuidedWritingItemProps> = ({
  exercise,
  variant,
  onNext,
  onBack,
  onFinished,
  learner,
  feedbackRequest,
  model: modelOverride,
  initial = null,
  finalActions,
}) => {
  const { t } = useTranslation();
  const authFetch = useAuthFetch();
  const { content } = exercise;

  const [text, setText] = useState(initial?.text ?? "");
  const [feedback, setFeedback] = useState<WritingFeedback | null>(initial?.feedback ?? null);
  const [rewriting, setRewriting] = useState(false);
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState(false);
  // Fórum: "Post comment" com o campo vazio mostra o aviso junto ao campo.
  const [emptyWarning, setEmptyWarning] = useState(false);
  const forum = content.forum_post ?? null;

  const stage: "first" | "rewrite" = feedback ? "rewrite" : "first";
  const done = feedback?.stage === "rewrite";

  const send = async () => {
    if (sending || !text.trim() || done) return;
    setSending(true);
    try {
      let data: WritingFeedback;
      if (feedbackRequest) {
        data = await feedbackRequest(text, stage);
      } else {
        const res = await authFetch("/api/practice/writing/feedback/", {
          method: "POST",
          // ui_language: os comentários do feedback vêm na língua da interface.
          json: { exercise_id: exercise.id, answer: text, variant, stage, ui_language: getActiveLanguage() },
        });
        if (!res.ok) throw new Error(String(res.status));
        data = (await res.json()) as WritingFeedback;
      }
      setFeedback(data);
      setRewriting(false);
      if (data.stage === "rewrite") onFinished?.();
    } catch {
      setFailed(true);
    } finally {
      setSending(false);
    }
  };

  const editable = !feedback || rewriting;

  const source = content.source;
  let model: React.ReactNode = modelOverride ?? null;
  if (modelOverride) {
    // O modelo vem de fora (o chat do grupo numa lição).
  } else if (source?.type === "comment" && source.sections) {
    // Comentário modelo: o título do post a que responde e o comentário.
    model = (
      <div lang="en" className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-4">
        <p className="text-xs font-black uppercase tracking-widest text-white/80">{t("practiceForumModel")}</p>
        {source.title && <h3 className="text-lg font-black uppercase tracking-wide text-white">{renderBold(source.title)}</h3>}
        <ForumComment name="Model comment" text={source.sections.map((section) => section.text).join("\n\n")} />
      </div>
    );
  } else if (source?.type === "letter" && source.sections) {
    // Carta modelo: uma carta normal, sem os números de parágrafo do reading.
    model = <LetterCard paragraphs={source.sections.map((section) => ({ number: null, text: section.text }))} />;
  } else if (source?.type === "profile" && source.sections) {
    // Perfil modelo: a ficha e o perfil, como no livro.
    model = (
      <div className="space-y-3">
        {source.fact_file && <FactFile entries={source.fact_file} />}
        <ProfileCard title={source.title ?? ""} paragraphs={source.sections.map((section) => section.text)} />
      </div>
    );
  } else if (source?.sections) {
    model = (
      <article lang="en" className="space-y-3 rounded-2xl border border-white/10 bg-black/20 p-5">
        {source.title && <h3 className="text-center text-xl font-black text-white">{renderBold(source.title)}</h3>}
        {source.sections.map((section, index) => (
          <div key={index} className="space-y-1">
            {section.heading && <h4 className="text-lg font-bold text-indigo-200">{renderBold(section.heading)}</h4>}
            <p className="whitespace-pre-line text-lg leading-relaxed text-white/90">{renderBold(section.text)}</p>
          </div>
        ))}
      </article>
    );
  }

  const reference = (
    <div className="space-y-4">
      {model}
      <div className="space-y-2 rounded-2xl border border-white/10 bg-black/20 p-4">
        <p lang="en" className="text-lg leading-relaxed text-white">{renderBold(content.task ?? "")}</p>
        {content.task_text && content.task_text.length > 0 && (
          /* Excerto a que a tarefa responde (a carta ao editor do C2), num
             cartão de citação, como o excerto da lição de writing. */
          <figure className="space-y-1">
            <figcaption className="text-xs font-black uppercase tracking-widest text-white/80">{t("practiceTaskExtract")}</figcaption>
            <blockquote lang="en" className="space-y-2 rounded-xl border-l-4 border-indigo-300 bg-white/5 px-4 py-3">
              {content.task_text.map((paragraph, index) => (
                <p key={index} className="text-lg italic leading-relaxed text-white/90">{renderBold(paragraph)}</p>
              ))}
            </blockquote>
          </figure>
        )}
        {content.notes && (
          <ul lang="en" className="space-y-1">
            {content.notes.map((note) => (
              <li key={note} className="flex gap-2 text-white/90">
                <span aria-hidden="true" className="text-indigo-200">•</span>
                {renderBold(note)}
              </li>
            ))}
          </ul>
        )}
        {content.fact_file && <FactFile entries={content.fact_file} />}
        {content.word_count && <p className="text-sm font-bold text-amber-200">{content.word_count}</p>}
      </div>
    </div>
  );

  const feedbackPanel = feedback ? <WritingFeedbackView feedback={feedback} forum={!!forum} /> : null;

  if (forum) {
    const names = learner?.names ?? { firstName: "", lastName: "", username: "" };
    const learnerName = [names.firstName, names.lastName].filter(Boolean).join(" ") || names.username || "You";
    const fieldId = `writing-${exercise.id}`;
    const warningId = `writing-${exercise.id}-empty`;
    const submitDescriptionId = `writing-${exercise.id}-submit`;
    const post = () => {
      if (!text.trim()) {
        setEmptyWarning(true);
        return;
      }
      setEmptyWarning(false);
      void send();
    };
    const buttonClass =
      "min-h-11 rounded-xl px-5 text-sm font-black uppercase tracking-wider text-white disabled:cursor-not-allowed disabled:bg-black/20 disabled:text-white/80";
    return (
      <>
        <ReferenceSplit referenceLabel={t("writingTaskView")} mainLabel={t("writingAnswerView")} reference={reference}>
          <div className="space-y-4">
            <ForumPost post={forum}>
              {editable ? (
                <div className="flex gap-3">
                  <Avatar avatar={learner?.avatar} initials={getUserInitials(names.firstName, names.lastName, names.username)} />
                  <div className="min-w-0 flex-1 space-y-2">
                    <label htmlFor={fieldId} className="sr-only">
                      {rewriting ? t("practiceWritingRewrite") : t("practiceWritingYourText")}
                    </label>
                    <textarea
                      id={fieldId}
                      lang="en"
                      rows={6}
                      value={text}
                      placeholder="Write a comment…"
                      aria-describedby={emptyWarning ? warningId : undefined}
                      aria-invalid={emptyWarning || undefined}
                      onChange={(event) => {
                        setText(event.target.value);
                        if (event.target.value.trim()) setEmptyWarning(false);
                      }}
                      className="w-full resize-none rounded-xl border border-white/40 bg-black/20 p-3 text-lg leading-relaxed text-white outline-none placeholder:text-white/80 focus:border-indigo-300"
                    />
                    {emptyWarning && (
                      <p id={warningId} className="text-sm font-bold text-amber-200">
                        {t("practiceForumEmpty")}
                      </p>
                    )}
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-sm font-bold text-white/80">
                        {t("practiceWritingSentencesWords")
                          .replace("{sentences}", String(countSentences(text)))
                          .replace("{count}", String(countWords(text)))}
                      </span>
                      <span id={submitDescriptionId} className="sr-only">
                        {rewriting ? t("practiceForumRewriteDescription") : t("practiceForumSubmitDescription")}
                      </span>
                      <button
                        type="button"
                        lang="en"
                        onClick={post}
                        disabled={sending}
                        aria-describedby={submitDescriptionId}
                        className={`${buttonClass} bg-indigo-700 hover:bg-indigo-800`}
                      >
                        {rewriting ? "Update comment" : "Post comment"}
                      </button>
                    </div>
                  </div>
                </div>
              ) : (
                <ForumComment name={learnerName} names={names} avatar={learner?.avatar} meta="just now" text={text} />
              )}
              {done && feedback?.possible_answer && (
                <ForumComment name={variant === "US" ? "Suggested answer" : "Possible answer"} text={feedback.possible_answer} />
              )}
            </ForumPost>

            {feedbackPanel}

            <div className="flex flex-wrap justify-end gap-2 border-t border-white/15 pt-4">
              {done ? (
                <>
                  <button type="button" onClick={() => onBack?.()} className="min-h-11 rounded-xl border border-white/40 bg-white/5 px-5 text-sm font-black uppercase tracking-wider text-white hover:bg-white/10">
                    {t("practiceBack")}
                  </button>
                  <button type="button" onClick={() => onNext?.()} className={`${buttonClass} bg-indigo-700 hover:bg-indigo-800`}>
                    {t("practiceNextExercise")}
                  </button>
                </>
              ) : (
                feedback &&
                !rewriting && (
                  <button
                    type="button"
                    lang="en"
                    onClick={() => setRewriting(true)}
                    aria-describedby={submitDescriptionId}
                    className="min-h-11 rounded-xl border border-white/40 bg-white/5 px-5 text-sm font-black uppercase tracking-wider text-white hover:bg-white/10"
                  >
                    Edit comment
                  </button>
                )
              )}
            </div>
            {feedback && !rewriting && !done && (
              <span id={submitDescriptionId} className="sr-only">
                {t("practiceForumRewriteDescription")}
              </span>
            )}
          </div>
        </ReferenceSplit>

        <AlertModal
          isOpen={failed}
          onClose={() => setFailed(false)}
          title={t("practiceErrorTitle")}
          body={t("practiceAnswerFailed")}
          labelledBy="practice-writing-error-title"
        />
      </>
    );
  }

  return (
    <>
      <ReferenceSplit referenceLabel={t("writingTaskView")} mainLabel={t("writingAnswerView")} reference={reference}>
        <div className="space-y-4">
          <div className="space-y-2">
            <div className="flex items-center justify-between gap-2">
              <label htmlFor={`writing-${exercise.id}`} className="text-xs font-black uppercase tracking-widest text-white/80">
                {rewriting ? t("practiceWritingRewrite") : t("practiceWritingYourText")}
              </label>
              <span className="text-sm font-bold text-white/80">
                {t("practiceWritingWords").replace("{count}", String(countWords(text)))}
              </span>
            </div>
            <textarea
              id={`writing-${exercise.id}`}
              lang="en"
              rows={10}
              value={text}
              disabled={!editable}
              onChange={(event) => setText(event.target.value)}
              className="w-full resize-none rounded-2xl border border-white/40 bg-black/20 p-4 text-lg leading-relaxed text-white outline-none focus:border-indigo-300 disabled:cursor-default"
            />
          </div>

          {feedbackPanel}

          <div className="flex flex-wrap justify-end gap-2 border-t border-white/15 pt-4">
            {finalActions && done ? (
              finalActions
            ) : finalActions && feedback && !rewriting ? (
              <>
                <button type="button" onClick={() => setRewriting(true)} className="min-h-11 rounded-xl border border-white/40 bg-white/5 px-5 text-sm font-black uppercase tracking-wider text-white hover:bg-white/10">
                  {t("practiceWritingRewrite")}
                </button>
                {finalActions}
              </>
            ) : done ? (
              <>
                <button type="button" onClick={() => onBack?.()} className="min-h-11 rounded-xl border border-white/40 bg-white/5 px-5 text-sm font-black uppercase tracking-wider text-white hover:bg-white/10">
                  {t("practiceBack")}
                </button>
                <button type="button" onClick={() => onNext?.()} className="min-h-11 rounded-xl bg-indigo-700 px-5 text-sm font-black uppercase tracking-wider text-white hover:bg-indigo-800">
                  {t("practiceNextExercise")}
                </button>
              </>
            ) : (
              <>
                {feedback && !rewriting && (
                  <button type="button" onClick={() => setRewriting(true)} className="min-h-11 rounded-xl border border-white/40 bg-white/5 px-5 text-sm font-black uppercase tracking-wider text-white hover:bg-white/10">
                    {t("practiceWritingRewrite")}
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => void send()}
                  disabled={sending || !text.trim() || (Boolean(feedback) && !rewriting)}
                  className="min-h-11 rounded-xl bg-indigo-700 px-5 text-sm font-black uppercase tracking-wider text-white hover:bg-indigo-800 disabled:cursor-not-allowed disabled:bg-black/20 disabled:text-white/80"
                >
                  {rewriting ? t("practiceWritingSendRewrite") : t("practiceWritingSend")}
                </button>
              </>
            )}
          </div>
        </div>
      </ReferenceSplit>

      <AlertModal
        isOpen={failed}
        onClose={() => setFailed(false)}
        title={t("practiceErrorTitle")}
        body={t("practiceAnswerFailed")}
        labelledBy="practice-writing-error-title"
      />
    </>
  );
};
