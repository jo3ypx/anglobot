// src/components/chat/assessment/exam/exercises/reading_use_of_english/GappedText.tsx
//
// Texto com lacunas [[N]] transformadas em campos de resposta, usado por
// MultipleChoiceCloze, OpenCloze e WordFormation. Suporta imagens
// [[IMAGE:ficheiro]] e textos em formato de email ("From:"/"To:").
//
// Por omissão cada lacuna é uma caixa de texto. Com `renderGap`, quem usa o
// componente desenha o campo da lacuna (por exemplo, um selector com as opções
// dessa lacuna, para o aluno escolher sem sair do texto).

import { API_BASE_URL, EXAM_MEDIA_PATH } from "../../../../../../lib/api";
import { renderBold } from "../../../utils/markdown";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { InlineGapInput } from "../../../shared/ui/InlineGapInput";

/**
 * Interpreta os marcadores do texto — [[N]] e [[N:BASE]] as lacunas,
 * [[IMAGE:ficheiro]] as imagens — e desenha o resultado. Uma imagem no início
 * do texto fica ao lado dele; as restantes ficam na sua linha.
 */
export const GappedText: React.FC<{
  /** Texto com os marcadores das lacunas e das imagens. */
  text: string;
  /** Respostas dadas até agora, por chave "{exercisePrefix}-{N}". */
  answers: Record<string, string>;
  /** Guarda o texto escrito na lacuna indicada. */
  onSelect: (q: string, val: string) => void;
  /** Lacunas só de leitura (a rever o exercício, sem poder alterar). */
  readOnly?: boolean;
  /** Prefixo da chave de cada resposta: "{exercisePrefix}-{N}". */
  exercisePrefix: string | number;
  /** Campo de cada lacuna, em vez da caixa de texto por omissão. */
  renderGap?: (questionNumber: number, questionKey: string) => React.ReactNode;
}> = ({ text, answers, onSelect, readOnly, exercisePrefix, renderGap }) => {
  const { t } = useTranslation();

  // Com um [[IMAGE:ficheiro]] no início do texto, a imagem fica ao lado dele,
  // presa ao topo e inteira: esticá-la à altura do texto fazia de uma
  // fotografia larga uma tira alta e estreita, com o motivo cortado.
  const leadingImageMatch = text.trimStart().match(/^\[\[IMAGE:([^\]]+)\]\]/);
  if (leadingImageMatch) {
    const imageFile = leadingImageMatch[1].trim();
    // O marcador já traz o caminho relativo a EXAM_MEDIA_PATH.
    const imageSrc = `${API_BASE_URL}${EXAM_MEDIA_PATH}/${imageFile}`;
    const imageAlt = imageFile.replace(/\.[^/.]+$/, "").replace(/[-_]/g, " ");
    const remainingText = text.trimStart().slice(leadingImageMatch[0].length);
    return (
      <div className="flex items-start gap-5">
        <img
          src={imageSrc}
          alt={t("illustrationAlt").replace("{name}", imageAlt)}
          className="w-48 max-h-72 shrink-0 self-start rounded-xl border border-white/10 object-contain"
        />
        <div className="flex-1 min-w-0">
          <GappedText
            text={remainingText}
            answers={answers}
            onSelect={onSelect}
            readOnly={readOnly}
            exercisePrefix={exercisePrefix}
            renderGap={renderGap}
          />
        </div>
      </div>
    );
  }

  // Um bloco que começa por "From: X" seguido de "To: Y" é mostrado como uma
  // caixa de email.
  const renderInlineParts = (str: string, keyPrefix: string) =>
    str.split(/(\[\[(?:\d+(?::[A-Z]+)?|IMAGE:[^\]]+)\]\])/g).map((part, i) => {
      const gapMatch = part.match(/^\[\[(\d+)(?::([A-Z]+))?\]\]$/);
      if (gapMatch) {
        const qnum = parseInt(gapMatch[1]);
        const qKey = `${exercisePrefix}-${qnum}`;
        const baseWord = gapMatch[2];
        if (renderGap) {
          return (
            <span key={`${keyPrefix}-${i}`} className="inline-flex items-center gap-1.5 mx-1">
              <span className="text-indigo-300 font-black text-xs">({qnum})</span>
              {renderGap(qnum, qKey)}
            </span>
          );
        }
        return (
          <span key={`${keyPrefix}-${i}`} className="inline-flex items-center gap-1.5 mx-1">
            <span className="text-indigo-300 font-black text-xs">({qnum})</span>
            <InlineGapInput
              value={answers[qKey] ?? ""}
              disabled={readOnly}
              onChange={(value) => onSelect(qKey, value)}
              ariaLabel={
                baseWord
                  ? t("answerForQuestionFromWord").replace("{number}", String(qnum)).replace("{word}", baseWord)
                  : t("answerForQuestion").replace("{number}", String(qnum))
              }
              minWidth="min-w-[7rem]"
            />
            {baseWord && (
              <span className="text-indigo-300 text-xs font-black uppercase tracking-wide">
                ({baseWord})
              </span>
            )}
          </span>
        );
      }

      const imageMatch = part.match(/^\[\[IMAGE:([^\]]+)\]\]$/);
      if (imageMatch) {
        const imageFile = imageMatch[1].trim();
        const imageSrc = `${API_BASE_URL}${EXAM_MEDIA_PATH}/${imageFile}`;
        const imageAlt = imageFile.replace(/\.[^/.]+$/, "").replace(/[-_]/g, " ");
        return (
          <img
            key={`${keyPrefix}-${i}`}
            src={imageSrc}
            alt={t("illustrationAlt").replace("{name}", imageAlt)}
            className="float-left w-56 max-w-full mr-4 mb-2 rounded-xl border border-white/10"
          />
        );
      }

      return <span key={`${keyPrefix}-${i}`}>{renderBold(part)}</span>;
    });

  const rawBlocks = text.split(/\n\s*\n/).map((b) => b.trim()).filter(Boolean);
  const emailHeaderRe = /^From:\s*(.+?)\s*\nTo:\s*(.+?)\s*$/;
  const hasEmailBlocks = rawBlocks.some((b) => emailHeaderRe.test(b));

  if (hasEmailBlocks) {
    type Group =
      | { type: "email"; from: string; to: string; bodyBlocks: string[] }
      | { type: "plain"; blocks: string[] };
    const groups: Group[] = [];
    for (const block of rawBlocks) {
      const m = block.match(emailHeaderRe);
      if (m) {
        // m[1] é o remetente (From) e m[2] o destinatário (To).
        groups.push({ type: "email", from: m[1].trim(), to: m[2].trim(), bodyBlocks: [] });
        continue;
      }
      const last = groups[groups.length - 1];
      if (last && last.type === "email") {
        last.bodyBlocks.push(block);
      } else if (last && last.type === "plain") {
        last.blocks.push(block);
      } else {
        groups.push({ type: "plain", blocks: [block] });
      }
    }

    return (
      <div className="space-y-4">
        {groups.map((g, gi) =>
          g.type === "email" ? (
            <div
              key={gi}
              className="max-w-sm mx-auto rounded-xl overflow-hidden border border-indigo-400/30 shadow-xl"
            >
              <div className="bg-indigo-500/20 px-3 py-2 flex items-center gap-1.5 border-b border-indigo-400/30">
                <span className="w-2.5 h-2.5 rounded-full bg-red-400/70" />
                <span className="w-2.5 h-2.5 rounded-full bg-amber-400/70" />
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-400/70" />
                <span className="text-white/80 text-xs font-semibold ml-2">{t("mailWindowLabel")}</span>
              </div>
              <div className="bg-indigo-500/20">
                <div className="px-4 py-2.5 border-b border-indigo-400/40 space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="text-white/80 text-xs w-10 shrink-0">{t("emailToLabel")}</span>
                    <span className="text-white text-sm bg-indigo-700 rounded-full px-2.5 py-0.5">
                      {g.to}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-white/80 text-xs w-10 shrink-0">{t("emailFromLabel")}</span>
                    <span className="text-white text-sm bg-indigo-700 rounded-full px-2.5 py-0.5">
                      {g.from}
                    </span>
                  </div>
                </div>
                <div className="px-4 py-3 space-y-2">
                  {g.bodyBlocks.map((body, bi) => (
                    <p
                      key={bi}
                      className="text-white text-lg leading-relaxed text-left"
                    >
                      {renderInlineParts(body, `${gi}-${bi}`)}
                    </p>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <p
              key={gi}
              className="text-white/90 text-lg leading-loose overflow-hidden text-left"
            >
              {g.blocks.map((b, bi) => (
                <span key={bi}>{renderInlineParts(b, `${gi}-${bi}`)} </span>
              ))}
            </p>
          ),
        )}
      </div>
    );
  }

  return (
    <p className="text-white/90 text-lg leading-loose overflow-hidden text-left whitespace-pre-line">
      {renderInlineParts(text, "main")}
    </p>
  );
};
