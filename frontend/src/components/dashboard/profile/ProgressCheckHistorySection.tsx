/**
 * src/components/dashboard/profile/ProgressCheckHistorySection.tsx
 *
 * Secção "Progress Checks" da página de Perfil, em três camadas: uma gaveta por
 * nível, dentro dela uma gaveta por unidade, e dentro dessa uma linha por
 * tentativa.
 *
 * **A ordem é a data mais recente em cima**, nas três. Quem ordena as
 * tentativas é o servidor (selectors/exam/exam.py: progress_check_history_get,
 * `order_by("-completed_at")`), e agrupar pela ordem em que elas chegam dá as
 * gavetas já ordenadas.
 *
 * O nível sai do `unit_code` ("C2_U1" → "C2"), que é o que o servidor manda; não
 * é preciso campo novo na resposta.
 *
 * Fica separada do
 * ExamHistorySection.tsx porque os campos de feedback são diferentes
 * (reading_use_of_english num só campo aqui, reading e use_of_english
 * separados no exame).
 *
 * A nota vai com uma casa decimal, como no ExamHistorySection: arredondada à
 * unidade, uma tentativa de 54,6% apareceria como 55% ao lado da cruz, e 55% é
 * exactamente a nota mínima (selectors/progress_check:PROGRESS_CHECK_PASS_THRESHOLD).
 */

import React from "react";
import { ClipboardCheck, CheckCircle2, X, ChevronDown } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { FeedbackPanel } from "../FeedbackPanel";
import { InfoToggle } from "./InfoTile";
import { ProfileLevelDrawer } from "./ProfileLevelDrawer";
import { profilePanelId, profileShortDate } from "../../../lib/profileLists";
import type { ProgressCheckHistoryEntry } from "../../../hooks/dashboard/profile/useExamHistory";

/** Código de unidade como o servidor o escreve: nível, underscore, "U" e o número. */
const UNIT_CODE = /^([A-Z][0-9])_U([0-9]+)$/;

/** O nível de um código de unidade ("C2_U1" → "C2"); o próprio código se não bater certo. */
function levelOf(unitCode: string): string {
  return UNIT_CODE.exec(unitCode)?.[1] ?? unitCode;
}

/** As tentativas de uma unidade, dentro da gaveta do nível. */
interface UnitGroup {
  /** Código da unidade ("C2_U1"). */
  unitCode: string;
  /** Título da unidade, como o servidor o manda. */
  unitTitle: string;
  /** As tentativas dessa unidade, pela ordem em que o servidor as mandou. */
  attempts: ProgressCheckHistoryEntry[];
}

/** Um nível com as suas unidades avaliadas. */
interface PCLevelGroup {
  /** Nível CEFR ("C2"). */
  level: string;
  /** As unidades desse nível, pela ordem em que apareceram. */
  units: UnitGroup[];
}

/**
 * Agrupa as tentativas por nível e por unidade **sem as reordenar**.
 *
 * O servidor manda-as da mais recente para a mais antiga; a ordem em que os
 * níveis e as unidades aparecem aqui é a da sua tentativa mais recente, que é
 * a ordem que a secção quer.
 */
function groupByLevelAndUnit(history: ProgressCheckHistoryEntry[]): PCLevelGroup[] {
  const levels: PCLevelGroup[] = [];
  for (const pc of history) {
    const levelCode = levelOf(pc.unit_code);
    let level = levels.find((l) => l.level === levelCode);
    if (!level) {
      level = { level: levelCode, units: [] };
      levels.push(level);
    }
    const unit = level.units.find((u) => u.unitCode === pc.unit_code);
    if (unit) unit.attempts.push(pc);
    else level.units.push({ unitCode: pc.unit_code, unitTitle: pc.unit_title, attempts: [pc] });
  }
  return levels;
}

/** Props da `ProgressCheckHistorySection`. */
interface ProgressCheckHistorySectionProps {
  /** Progress Checks já feitos, do mais recente para o mais antigo. */
  progressCheckHistory: ProgressCheckHistoryEntry[];
  /** Os dados ainda estão a carregar; mostra os esqueletos. */
  loading: boolean;
  /** Ids das tentativas com o painel de feedback aberto. */
  expandedIds: Set<number>;
  /** Abre ou fecha o feedback da tentativa indicada. */
  onToggle: (id: number) => void;
  /** A explicação da secção está aberta. */
  infoOpen: boolean;
  /** Abre ou fecha a explicação da secção. */
  onToggleInfo: () => void;
}

/**
 * Desenha uma linha por tentativa, com a unidade, a nota e a data; a linha
 * aberta mostra por baixo o `FeedbackPanel` dessa tentativa.
 */
export const ProgressCheckHistorySection: React.FC<
  ProgressCheckHistorySectionProps
> = ({ progressCheckHistory, loading, expandedIds, onToggle, infoOpen, onToggleInfo }) => {
  const { t } = useTranslation();

  /**
   * O número da unidade a partir do código interno ("A1_U1" → "unidade 1"). O
   * nível já está na gaveta por cima; um código de outra forma fica como está.
   */
  const unitLabel = (code: string): string => {
    const parts = UNIT_CODE.exec(code);
    return parts ? `${t("unitSingular")} ${parts[2]}` : code;
  };

  const levels = groupByLevelAndUnit(progressCheckHistory);

  return (
    <div className="profile-section">
      <InfoToggle
        id="progress-checks"
        metric={t("progressChecks")}
        info={t("progressChecksInfo")}
        open={infoOpen}
        onToggle={onToggleInfo}
        trailing={
          !loading && (
            <span className="ml-auto px-3 py-1 bg-indigo-500/10 border border-indigo-500/20 rounded-full text-indigo-300 text-xs font-black uppercase tracking-widest">
              {progressCheckHistory.length}
            </span>
          )
        }
      >
        <ClipboardCheck size={24} className="text-indigo-300" aria-hidden="true" />
        <h3 className="text-xl font-bold italic uppercase tracking-tighter">
          {t("progressChecks")}
        </h3>
      </InfoToggle>
      {loading ? (
        <div className="space-y-3">
          {[1, 2].map((i) => (
            <div
              key={i}
              className="h-14 bg-white/5 rounded-2xl animate-pulse"
            />
          ))}
        </div>
      ) : progressCheckHistory.length === 0 ? (
        <div className="flex flex-col items-center py-8 gap-3">
          <ClipboardCheck size={36} className="text-white/80" />
          <p className="text-white/80 text-sm italic">
            {t("noProgressChecksYet")}
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {levels.map((group, levelIndex) => (
          <ProfileLevelDrawer
            key={group.level}
            level={group.level}
            summary={
              group.units.length === 1
                ? t("unitSingularCount")
                : t("unitPluralCount").replace("{n}", String(group.units.length))
            }
            date={group.units[0].attempts[0].completed_at}
            accentClass="text-indigo-300"
            defaultOpen={levelIndex === 0}
            panelId={profilePanelId("pc-level", group.level)}
          >
          {group.units.map((unit) => (
          <div key={unit.unitCode} className="space-y-3">
            {/* O cabeçalho da unidade não abre nem fecha: dentro de um nível as
                unidades são poucas, e uma terceira gaveta obrigava a três
                cliques para chegar a uma nota. */}
            <p className="px-2 text-xs font-black uppercase tracking-[0.2em] text-white/80">
              {unitLabel(unit.unitCode)} — {unit.unitTitle}
            </p>
          {unit.attempts.map((pc) => (
            <div
              key={pc.session_id}
              className="bg-white/5 border border-white/5 rounded-2xl hover:bg-white/10 transition-all"
            >
              <div className="flex w-full min-w-max items-center justify-between px-6 py-4">
                <div className="flex items-center gap-4">
                  {pc.passed ? (
                    <CheckCircle2
                      size={18}
                      className="text-emerald-300 shrink-0"
                    />
                  ) : (
                    <X size={18} className="text-red-400/70 shrink-0" />
                  )}
                  <div>
                    <p className="flex flex-wrap items-center gap-2 text-white text-sm font-bold">
                      {/* A unidade está no cabeçalho por cima; aqui fica o que
                          distingue esta tentativa das outras da mesma unidade. */}
                      {pc.passed ? t("examPassed") : t("examFailed")}
                      {pc.demo && (
                        <span className="rounded-full border border-amber-300/30 bg-amber-300/10 px-2 py-0.5 text-[0.625rem] font-black uppercase tracking-widest text-amber-200">
                          {t("progressCheckDemo")}
                        </span>
                      )}
                    </p>
                    <p className="text-white/80 text-xs uppercase tracking-widest font-bold mt-0.5">
                      {pc.score.toFixed(1)}%
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-3 shrink-0 ml-4">
                  {pc.completed_at && (
                    <span className="text-white/80 text-xs font-bold uppercase tracking-widest">
                      {profileShortDate(pc.completed_at)}
                    </span>
                  )}
                  <button
                    type="button"
                    onClick={() => onToggle(pc.session_id)}
                    aria-expanded={expandedIds.has(pc.session_id)}
                    aria-controls={`pc-feedback-${pc.session_id}`}
                    aria-label={`${expandedIds.has(pc.session_id) ? t("hideFeedback") : t("showFeedback")}: ${pc.unit_title}${pc.completed_at ? ` · ${profileShortDate(pc.completed_at)}` : ""}`}
                    className="min-h-11 min-w-11 p-1.5 rounded-full hover:bg-white/10 transition-colors"
                  >
                    <ChevronDown
                      aria-hidden="true"
                      size={16}
                      className={`text-white/80 transition-transform ${
                        expandedIds.has(pc.session_id) ? "rotate-180" : ""
                      }`}
                    />
                  </button>
                </div>
              </div>
              {expandedIds.has(pc.session_id) && (
                <div id={`pc-feedback-${pc.session_id}`} className="border-t border-white/5">
                  <FeedbackPanel
                    sections={[
                      { label: t("feedbackModuleListening"), pattern: pc.feedback.listening },
                      {
                        label: t("feedbackModuleReadingUseOfEnglish"),
                        pattern: pc.feedback.reading_use_of_english,
                      },
                      { label: t("feedbackModuleWriting"), criteria: pc.feedback.writing },
                      { label: t("feedbackModuleSpeaking"), criteria: pc.feedback.speaking },
                    ]}
                  />
                </div>
              )}
            </div>
          ))}
          </div>
          ))}
          </ProfileLevelDrawer>
          ))}
        </div>
      )}
    </div>
  );
};
