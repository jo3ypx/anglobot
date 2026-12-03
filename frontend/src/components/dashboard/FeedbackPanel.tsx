/**
 * src/components/dashboard/FeedbackPanel.tsx
 *
 * Painel expansível de feedback por módulo, usado pelo cartão do Exame de
 * Nível e pelo do Progress Check (Profile.tsx). Recebe a lista de secções já
 * resolvida pelo chamador, porque ExamFeedback e ProgressCheckFeedback só
 * diferem em reading/use_of_english estarem separados ou combinados. O texto é
 * por módulo e nunca refere perguntas concretas certas ou erradas.
 *
 * Os critérios do Writing e do Speaking saem pelos rótulos de
 * `lib/writingCriteria.ts`; com mais do que um exercício avaliado, cada bloco
 * leva o número do seu, que é a chave por que o servidor os agrupa.
 *
 * O que vem gravado tem três formas (ver CriteriaFeedback, em
 * useExamHistory.ts), e é aqui que se reduzem a uma: o `criteriaBlocks`
 * devolve os blocos a desenhar, descartando o que não é um exercício avaliado.
 */
import { useTranslation } from "../../hooks/i18n/useTranslation";
import type {
  PatternFeedback,
  CriteriaFeedback,
  CriterionScore,
} from "../../hooks/dashboard/profile/useExamHistory";
import { CRITERION_LABEL_KEYS } from "../../lib/writingCriteria";

/** Uma secção do painel: o nome do módulo e o feedback que lhe pertence. */
export interface FeedbackModuleSection {
  /** Nome do módulo, já traduzido pelo chamador. */
  label: string;
  /** Listening, Reading e Use of English: texto por padrão. */
  pattern?: PatternFeedback;
  /** Writing e Speaking: feedback por critério CEFR, numa das três formas. */
  criteria?: CriteriaFeedback;
}

/** Um bloco a desenhar: o rótulo do exercício (vazio quando não há) e os critérios. */
type CriteriaBlockData = [label: string, criteria: Record<string, CriterionScore>];

/**
 * Os critérios de um valor, quando ele é um conjunto deles: um critério
 * reconhece-se por trazer uma justificação. Serve para distinguir um
 * dicionário de critérios de um dicionário de exercícios, e para apanhar os
 * critérios espalhados no topo de uma entrada que não tem `criteria`.
 */
function criteriaOf(value: unknown): Record<string, CriterionScore> | null {
  if (!value || typeof value !== "object" || Array.isArray(value)) return null;
  const pairs = Object.entries(value as Record<string, unknown>).filter(
    ([, v]) => v !== null && typeof v === "object" && "justification" in (v as object),
  );
  return pairs.length > 0 ? (Object.fromEntries(pairs) as Record<string, CriterionScore>) : null;
}

/**
 * Reduz o que está gravado aos blocos a desenhar.
 *
 * A chave `objective` do Progress Check é o certo-ou-errado por pergunta e
 * fica fora. Um módulo cujos critérios estejam no próprio dicionário dá um
 * bloco só, sem rótulo. Um bloco sem critério nenhum não se desenha — era de
 * onde vinham os cabeçalhos vazios.
 */
function criteriaBlocks(entries: CriteriaFeedback | undefined): CriteriaBlockData[] {
  if (!entries) return [];
  const flat = criteriaOf(entries);
  if (flat) return [["", flat]];
  return Object.entries(entries)
    .filter(([key]) => key !== "objective")
    .map(([key, entry]): CriteriaBlockData => {
      const declared = (entry as { criteria?: Record<string, CriterionScore> })?.criteria;
      return [key, criteriaOf(declared) ?? criteriaOf(entry) ?? {}];
    })
    .filter(([, criteria]) => Object.keys(criteria).length > 0);
}

/**
 * Desenha o feedback por critério de um módulo: uma linha por critério, com o
 * nome à esquerda e a justificação à direita. Sem entradas não desenha nada.
 */
function CriteriaBlock({ entries }: { entries: CriteriaFeedback }) {
  const { t } = useTranslation();
  const items = criteriaBlocks(entries);
  if (items.length === 0) return null;
  return (
    <div className="space-y-3">
      {items.map(([exerciseNumber, criteria]) => (
        <div key={exerciseNumber} className="space-y-1.5">
          {/* O número do exercício só aparece havendo mais do que um, e só
              sendo um número: a chave pode ser o tipo do exercício, e um
              identificador técnico não é um rótulo para o aluno. */}
          {items.length > 1 && /^\d+$/.test(exerciseNumber) && (
            <p className="text-white/80 text-xs font-black uppercase tracking-widest">
              {t("exerciseLabel")} {exerciseNumber}
            </p>
          )}
          {Object.entries(criteria).map(([criterion, data]) => (
            <div key={criterion} className="flex items-start gap-2">
              <span className="text-indigo-300 text-xs font-black uppercase tracking-wide shrink-0 mt-0.5 w-32">
                {CRITERION_LABEL_KEYS[criterion]
                  ? t(CRITERION_LABEL_KEYS[criterion])
                  : criterion.replace(/_/g, " ")}
              </span>
              <p className="text-white/80 text-sm leading-relaxed">
                {data.justification}
              </p>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}

/**
 * Desenha uma secção por módulo com feedback. Se nenhuma secção tiver
 * conteúdo, mostra a linha de "ainda não disponível" em vez do painel.
 */
export function FeedbackPanel({ sections }: { sections: FeedbackModuleSection[] }) {
  const { t } = useTranslation();

  /** Alguma secção tem texto por padrão ou feedback por critério. */
  const hasAnyContent = sections.some(
    (s) =>
      (s.pattern && (s.pattern.strengths || s.pattern.areas_to_improve)) ||
      criteriaBlocks(s.criteria).length > 0,
  );

  if (!hasAnyContent) {
    return (
      <p className="text-white/80 text-sm italic px-2 py-3">
        {t("feedbackNotAvailableYet")}
      </p>
    );
  }

  return (
    <div className="space-y-5 px-2 py-3">
      {sections.map((section) => {
        const hasPattern =
          section.pattern && (section.pattern.strengths || section.pattern.areas_to_improve);
        const hasCriteria = criteriaBlocks(section.criteria).length > 0;
        if (!hasPattern && !hasCriteria) return null;

        return (
          <div key={section.label} className="space-y-2">
            <h4 className="text-white/80 text-xs font-black uppercase tracking-widest">
              {section.label}
            </h4>
            {hasPattern && (
              <div className="space-y-2">
                {section.pattern!.strengths && (
                  <p className="text-emerald-300/80 text-sm leading-relaxed">
                    {section.pattern!.strengths}
                  </p>
                )}
                {section.pattern!.areas_to_improve && (
                  <p className="text-amber-300/80 text-sm leading-relaxed">
                    {section.pattern!.areas_to_improve}
                  </p>
                )}
              </div>
            )}
            {hasCriteria && <CriteriaBlock entries={section.criteria!} />}
          </div>
        );
      })}
    </div>
  );
}
