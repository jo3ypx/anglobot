/**
 * src/components/chat/lesson/OpenAnswerNote.tsx
 *
 * A nota que se segue à resposta do bot num momento aberto: o que faltou na
 * resposta e a frase do aluno corrigida.
 *
 * O servidor manda um juízo em dados — se a resposta respondeu à pergunta, se
 * deu a razão, o tipo de erro e a frase reescrita
 * (services/ai/engines/open_answer_judgement.py) — e é aqui que as frases se
 * escrevem, na língua da interface. O modelo local é pequeno e não escreve
 * português europeu de confiança; a única coisa que ele escreve e o aluno lê é
 * a frase reescrita, que já vem validada contra as palavras do próprio aluno.
 */

import React from "react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import type { OpenAnswerJudgement } from "../../../lib/lessonScript";

/** Chave da explicação de cada tipo de erro, como a i18n a regista. */
const ERROR_TYPE_KEYS: Record<string, string> = {
  word_order: "openErrorWordOrder",
  verb_tense: "openErrorVerbTense",
  verb_form: "openErrorVerbForm",
  agreement: "openErrorAgreement",
  article: "openErrorArticle",
  preposition: "openErrorPreposition",
  plural: "openErrorPlural",
  word_choice: "openErrorWordChoice",
  spelling: "openErrorSpelling",
};

/** Props do `OpenAnswerNote`. */
export interface OpenAnswerNoteProps {
  /** O juízo do servidor; sem ele o componente não desenha nada. */
  judgement: OpenAnswerJudgement | null | undefined;
}

/**
 * Desenha a nota. Cada linha só entra quando há alguma coisa firme a dizer:
 * um campo a `null` é "não se sabe" e fica em silêncio.
 */
export const OpenAnswerNote: React.FC<OpenAnswerNoteProps> = ({ judgement }) => {
  const { t } = useTranslation();
  if (!judgement) return null;

  const { answered, gave_reason: gaveReason, error_type: errorType, fixed } = judgement;
  // "yes" não se comenta: dizer "respondeste à pergunta" a quem respondeu é
  // ruído. Só o que ficou por fazer é que vale uma linha.
  const contentKey =
    answered === "partly" ? "openAnsweredPartly" : answered === "no" ? "openAnsweredNo" : null;
  const reasonKey = gaveReason === false ? "openNoReason" : null;
  const errorKey = errorType ? ERROR_TYPE_KEYS[errorType] : null;
  if (!contentKey && !reasonKey && !(errorKey && fixed)) return null;

  return (
    <div className="mx-4 mb-3 space-y-1.5 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
      {contentKey && <p className="text-white/80 text-sm leading-relaxed">{t(contentKey)}</p>}
      {reasonKey && <p className="text-white/80 text-sm leading-relaxed">{t(reasonKey)}</p>}
      {errorKey && fixed && (
        <div className="space-y-1">
          <p className="text-white/80 text-sm leading-relaxed">{t(errorKey)}</p>
          <p className="text-emerald-300 text-sm font-bold leading-relaxed">{fixed}</p>
        </div>
      )}
    </div>
  );
};

export default OpenAnswerNote;
