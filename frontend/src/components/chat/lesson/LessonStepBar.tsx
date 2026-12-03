/**
 * src/components/chat/lesson/LessonStepBar.tsx
 *
 * Barra de steps da unidade no cabeçalho da lição: cada step com a sua barra
 * de cor, ícone e nome, marcado como concluído, actual ou bloqueado
 * (hooks/chat/lesson/lessonSteps.ts:lessonStepStates). O estado é dito também
 * em texto para o leitor de ecrã (não depende só da cor nem do ícone) e o
 * step actual tem aria-current="step". Em modo compacto (ecrãs estreitos) só
 * aparecem os ícones; o nome e o estado ficam no texto acessível.
 *
 * O progresso do step actual (0–100, `currentProgress`) enche o segmento
 * desse step: é a única barra de progresso da lição (o cabeçalho não tem outra).
 */
import React from "react";
import { CheckCircle2, Lock } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { lessonStepStates } from "../../../hooks/chat/lesson/lessonSteps";
import { lessonStepMeta } from "./lessonStepMeta";
import { agreeingKey } from "../../../lib/skillGender";

/** Props do `LessonStepBar`. */
interface LessonStepBarProps {
  /** Steps da unidade, pela ordem das lições. */
  steps: string[];
  /** Steps já concluídos nesta unidade. */
  completedStepIds: string[];
  /** Step em que o aluno está; null quando nenhum está activo. */
  activeStepId: string | null;
  /** Barra estreita: só os segmentos, sem os nomes dos steps. */
  compact: boolean;
  /** Progresso do step actual, de 0 a 100. */
  currentProgress?: number;
}

/**
 * Desenha um segmento por step: visto nos concluídos, cadeado nos por abrir, e
 * no actual a barra enchida por `currentProgress`.
 */
export const LessonStepBar: React.FC<LessonStepBarProps> = ({
  steps,
  completedStepIds,
  activeStepId,
  compact,
  currentProgress = 0,
}) => {
  const { t } = useTranslation();
  /** Estado de cada step (concluído, actual ou por abrir), pela mesma ordem. */
  const states = lessonStepStates(steps, completedStepIds, activeStepId);

  return (
    <nav aria-label={t("unitSteps")} className="mt-3 border-t border-white/15 pt-3">
      <ol
        className="grid gap-2"
        style={{ gridTemplateColumns: `repeat(${Math.max(states.length, 1)}, minmax(0, 1fr))` }}
      >
        {states.map((state) => {
          const meta = lessonStepMeta(state.id);
          const status = [
            state.current ? t("stepStatusCurrent") : null,
            state.completed
              ? t(agreeingKey("stepStatusCompleted", meta.labelKey))
              : state.locked
                ? t(agreeingKey("stepStatusLocked", meta.labelKey))
                : null,
          ]
            .filter(Boolean)
            .join(", ");
          const barColor = state.completed ? "bg-emerald-400" : "bg-white/30";
          const StatusIcon = state.completed ? CheckCircle2 : state.locked ? Lock : meta.Icon;
          const iconColor = state.completed
            ? "text-emerald-300"
            : state.current
              ? meta.color
              : "text-white/80";
          const labelColor = state.completed ? "text-emerald-300" : state.current ? "text-white" : "text-white/80";

          return (
            <li
              key={state.id}
              aria-current={state.current ? "step" : undefined}
              className="flex min-w-0 flex-col gap-1.5"
            >
              {state.current && !state.completed ? (
                <span aria-hidden="true" className="h-1 overflow-hidden rounded-full bg-white/30">
                  <span
                    className="block h-full rounded-full bg-indigo-300 transition-[width] duration-500"
                    style={{ width: `${Math.max(0, Math.min(currentProgress, 100))}%` }}
                  />
                </span>
              ) : (
                <span aria-hidden="true" className={`h-1 rounded-full ${barColor}`} />
              )}
              <span className={`flex min-w-0 items-center gap-1.5 ${compact ? "justify-center" : ""}`}>
                <StatusIcon size={16} aria-hidden="true" className={`shrink-0 ${iconColor}`} />
                <span
                  className={
                    compact
                      ? "sr-only"
                      : `truncate text-sm ${state.current ? "font-black" : "font-bold"} ${labelColor}`
                  }
                >
                  {t(meta.labelKey)}
                </span>
                {status && <span className="sr-only">{`: ${status}`}</span>}
              </span>
            </li>
          );
        })}
      </ol>
    </nav>
  );
};
