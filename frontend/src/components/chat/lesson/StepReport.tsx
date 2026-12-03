/**
 * src/components/chat/lesson/StepReport.tsx
 *
 * O relatório do fim de um step, desenhado a partir do que o servidor escreveu
 * (engine.summary_report). Usado pelo modal de conclusão e pela lista de
 * lições concluídas do perfil, para os dois mostrarem o mesmo.
 *
 * Três secções, todas opcionais menos a última: a contagem de acertos à
 * primeira, o juízo por área e o objectivo do step.
 *
 * O servidor manda nomes de secções, não frases (lesson/script/engine.py,
 * _areas_by_card: os títulos dos cartões de ficha do próprio step, repartidos
 * pelos acertos à primeira), e é aqui que as frases se escrevem. Os nomes
 * ficam em inglês, que é como a lição os ensina e como estavam no cartão.
 *
 * O objectivo e os nomes das áreas vêm do guião, onde o itálico do livro é
 * escrito como *itálico*, e são desenhados dentro de uma linha que já é toda
 * itálica: passam por plainText, que tira as marcas sem acrescentar ênfase
 * nenhuma por cima da que o estilo já dá.
 */

import React from "react";
import { getActiveLanguage } from "../../../i18n/language";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { plainText } from "../assessment/utils/markdown";
import { objectiveFor, type SummaryReport } from "../../../lib/lessonScript";

/** Uma secção de texto do relatório, com o título por cima. */
function ReportSection({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="space-y-1">
      <h4 className="text-white/50 text-[11px] font-black uppercase tracking-[0.2em]">{title}</h4>
      <p className="text-white/80 text-sm leading-relaxed">{children}</p>
    </div>
  );
}

/** Os nomes das áreas em itálico, separados por vírgulas. */
function AreaNames({ names }: { names: string[] }) {
  return (
    <>
      {names.map((name, index) => (
        <React.Fragment key={name}>
          {index > 0 && ", "}
          <em>{plainText(name)}</em>
        </React.Fragment>
      ))}
    </>
  );
}

/** Props do `StepReport`. */
export interface StepReportProps {
  /** O relatório do servidor; null num step sem relatório gravado. */
  report: SummaryReport | null;
  /** Texto a mostrar quando não há relatório nenhum. */
  fallback?: string;
}

/**
 * Desenha o relatório de um step. Sem relatório, mostra o `fallback`; sem
 * `fallback`, não desenha nada.
 */
export const StepReport: React.FC<StepReportProps> = ({ report, fallback }) => {
  const { t } = useTranslation();
  if (!report) {
    return fallback ? <p className="text-white/80 text-sm leading-relaxed">{fallback}</p> : null;
  }

  const { first_try: firstTry, feedback } = report;

  return (
    <div className="space-y-4 text-left">
      {firstTry && (
        <div className="flex items-baseline gap-2">
          <span className="text-emerald-300 text-2xl font-black tabular-nums">
            {firstTry.correct}/{firstTry.total}
          </span>
          <span className="text-white/60 text-xs font-bold uppercase tracking-widest">
            {t("scriptSummaryFirstTry")}
          </span>
        </div>
      )}

      {feedback && feedback.strong.length > 0 && (
        <ReportSection title={t("scriptSummaryStrengths")}>
          <AreaNames names={feedback.strong} />
        </ReportSection>
      )}

      {feedback && feedback.to_work_on.length > 0 && (
        <ReportSection title={t("scriptSummaryToImprove")}>
          <AreaNames names={feedback.to_work_on} />
        </ReportSection>
      )}

      <ReportSection title={t("scriptSummaryNowYouCan")}>
        <em>{plainText(objectiveFor(report, getActiveLanguage()))}</em>
      </ReportSection>
    </div>
  );
};

export default StepReport;
