/**
 * src/components/common/reference/WritingFeedbackView.tsx
 *
 * O feedback de um texto do aluno (guided_writing), desenhado num sítio só:
 * os tópicos obrigatórios, os critérios, o que melhorar, o que correu bem e a
 * resposta possível.
 *
 * Vive fora do GuidedWritingItem, que é o componente de **escrever**, porque
 * quem mostra o feedback são dois sítios: esse componente e a zona "O que
 * escreveste" do modal do roadmap, onde o aluno volta a ver o texto entregue
 * e o feedback sem voltar à lição.
 *
 * A resposta possível não é mostrada num post de fórum (o texto dos outros já
 * está lá) — daí `forum`.
 */
import React from "react";
import { Check, Circle, X } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { renderBold } from "../../chat/assessment/utils/markdown";
import type { WritingFeedback } from "../../../lib/practiceBank";
// O mesmo mapa serve o painel do histórico de avaliações (dashboard/FeedbackPanel.tsx).
import { CRITERION_LABEL_KEYS } from "../../../lib/writingCriteria";

/**
 * Desenha as secções do feedback que vêm preenchidas: tópicos, critérios,
 * melhorias, ponto forte, aviso de falha do modelo e resposta possível. Uma
 * secção vazia não é desenhada.
 */
export const WritingFeedbackView: React.FC<{
  /** Feedback do texto entregue, tal como vem do servidor. */
  feedback: WritingFeedback;
  /** Post de fórum: a resposta possível não se mostra. */
  forum?: boolean;
}> = ({ feedback, forum = false }) => {
  const { t } = useTranslation();
  return (
    <div className="space-y-4 rounded-2xl border border-white/10 bg-black/20 p-4">
              {feedback.notes.length > 0 && (
              <div>
                <h3 className="mb-1 text-xs font-black uppercase tracking-widest text-white/80">{t("practiceWritingTopics")}</h3>
                <ul className="space-y-1">
                  {feedback.notes.map((item) => (
                    <li key={item.note} className="flex items-center gap-2 text-white/90">
                      {item.mentioned === true && (
                        <Check size={14} aria-hidden="true" className="text-emerald-200" />
                      )}
                      {item.mentioned === false && (
                        <X size={14} aria-hidden="true" className="text-red-200" />
                      )}
                      {item.mentioned === null && (
                        <Circle size={14} aria-hidden="true" className="text-white/70" />
                      )}
                      <span lang="en">{item.note}</span>
                      {/* Por decidir (null): sem rótulo, para não afirmar o que
                          não se sabe. */}
                      {item.mentioned !== null && (
                        <span className="text-xs text-white/80">
                          {item.mentioned ? t("practiceWritingTopicIn") : t("practiceWritingTopicOut")}
                        </span>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
              )}

              {feedback.criteria.length > 0 && (
                <div>
                  <h3 className="mb-1 text-xs font-black uppercase tracking-widest text-white/80">{t("practiceWritingCriteria")}</h3>
                  <ul className="space-y-1">
                    {feedback.criteria.map((criterion) => (
                      <li key={criterion.name} className="text-white/90">
                        <span className={`mr-2 text-xs font-black uppercase tracking-wider ${criterion.met ? "text-emerald-200" : "text-red-200"}`}>
                          {criterion.met ? t("practiceWritingMet") : t("practiceWritingNotMet")}
                        </span>
                        <span className="font-bold text-white">{t(CRITERION_LABEL_KEYS[criterion.name] ?? "criterionContent")}</span>
                        {/* O comentário do critério vem do modelo na língua da
                            interface (writing_feedback.py, `feedback_language`):
                            sem `lang`, herda a da página, que é a dele. É a
                            citação que leva `lang="en"`, mais abaixo. */}
                        {criterion.comment && <span> — {criterion.comment}</span>}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {feedback.improvements.length > 0 && (
                <div>
                  <h3 className="mb-1 text-xs font-black uppercase tracking-widest text-white/80">{t("practiceWritingImprovements")}</h3>
                  {/* O lang fica na citação, que é a frase inglesa do aluno. O
                      conselho à volta é escrito na língua da interface, e
                      marcá-lo como inglês dava-o a ler assim a quem usa leitor
                      de ecrã. */}
                  <ul className="space-y-2">
                    {feedback.improvements.map((item) => (
                      <li key={item.quote} className="text-white/90">
                        <q lang="en" className="text-white">{item.quote}</q> — {item.advice}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {feedback.strength && (
                <div>
                  <h3 className="mb-1 text-xs font-black uppercase tracking-widest text-emerald-200">{t("practiceWritingStrength")}</h3>
                  <p className="text-white/90">
                    <q lang="en" className="text-white">{feedback.strength.quote}</q> — {feedback.strength.comment}
                  </p>
                </div>
              )}

              {feedback.model_failed && <p className="text-sm text-amber-200">{t("practiceWritingModelFailed")}</p>}

              {feedback.possible_answer && !forum && (
                <div>
                  <h3 className="mb-1 text-xs font-black uppercase tracking-widest text-white/80">{t("practiceWritingPossible")}</h3>
                  <p lang="en" className="whitespace-pre-line text-white/90">{renderBold(feedback.possible_answer)}</p>
                </div>
              )}
            </div>
  );
};
