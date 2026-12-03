/**
 * src/components/dashboard/profile/ExamHistorySection.tsx
 *
 * Secção "Exames de Nível" da página de Perfil: uma gaveta por nível tentado e,
 * dentro dela, uma linha por tentativa.
 *
 * **A ordem é a data mais recente em cima**, nas gavetas e nas tentativas. Quem
 * ordena as tentativas é o servidor (selectors/exam/exam.py: exam_history_get,
 * `order_by("-completed_at")`), e por isso agrupar por nível pela ordem em que
 * elas chegam dá as gavetas já ordenadas, sem uma segunda ordenação a poder
 * discordar da primeira.
 *
 * O nível saiu de cada linha e subiu para a gaveta: repetido em cada tentativa,
 * era a única coisa que distinguia duas linhas seguidas e lia-se mal.
 *
 * O estado de quais cartões têm o feedback expandido vive no Profile.tsx e
 * chega aqui por prop.
 */

import React from "react";
import { Award, CheckCircle2, X, ChevronDown } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { FeedbackPanel } from "../FeedbackPanel";
import { InfoToggle } from "./InfoTile";
import { ProfileLevelDrawer } from "./ProfileLevelDrawer";
import { profilePanelId, profileShortDate } from "../../../lib/profileLists";
import type { ExamHistoryEntry } from "../../../hooks/dashboard/profile/useExamHistory";

/** Um nível tentado com as suas tentativas, como as gavetas o desenham. */
interface ExamLevelGroup {
  /** Nível tentado ("B2"). */
  level: string;
  /** As tentativas desse nível, pela ordem em que o servidor as mandou. */
  attempts: ExamHistoryEntry[];
}

/**
 * Agrupa as tentativas por nível tentado **sem as reordenar**.
 *
 * O servidor manda-as da mais recente para a mais antiga; a ordem em que os
 * níveis aparecem aqui é a da sua tentativa mais recente, que é a ordem que a
 * secção quer.
 */
function groupExamsByLevel(history: ExamHistoryEntry[]): ExamLevelGroup[] {
  const groups: ExamLevelGroup[] = [];
  for (const exam of history) {
    const group = groups.find((g) => g.level === exam.level);
    if (group) group.attempts.push(exam);
    else groups.push({ level: exam.level, attempts: [exam] });
  }
  return groups;
}

/** Props da `ExamHistorySection`. */
interface ExamHistorySectionProps {
  /** Exames já feitos, do mais recente para o mais antigo. */
  examHistory: ExamHistoryEntry[];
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
 * Desenha uma linha por tentativa, com o nível, a nota e a data; a linha
 * aberta mostra por baixo o `FeedbackPanel` dessa tentativa.
 */
export const ExamHistorySection: React.FC<ExamHistorySectionProps> = ({
  examHistory,
  loading,
  expandedIds,
  onToggle,
  infoOpen,
  onToggleInfo,
}) => {
  const { t } = useTranslation();
  const levels = groupExamsByLevel(examHistory);

  return (
    <div className="profile-section">
      <InfoToggle
        id="level-exams"
        metric={t("levelExams")}
        info={t("levelExamsInfo")}
        open={infoOpen}
        onToggle={onToggleInfo}
        trailing={
          !loading && (
            <span className="ml-auto px-3 py-1 bg-amber-500/10 border border-amber-500/20 rounded-full text-amber-300 text-xs font-black uppercase tracking-widest">
              {examHistory.length}
            </span>
          )
        }
      >
        <Award size={24} className="text-amber-300" aria-hidden="true" />
        <h3 className="text-xl font-bold italic uppercase tracking-tighter">
          {t("levelExams")}
        </h3>
      </InfoToggle>
      {loading ? (
        <div className="space-y-3">
          {[1, 2].map((i) => (
            <div
              key={i}
              className="h-16 bg-white/5 rounded-2xl animate-pulse"
            />
          ))}
        </div>
      ) : examHistory.length === 0 ? (
        <div className="flex flex-col items-center py-8 gap-3">
          <Award size={36} className="text-white/80" />
          <p className="text-white/80 text-sm italic">
            {t("noExamsYet")}
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {levels.map((group, levelIndex) => (
          <ProfileLevelDrawer
            key={group.level}
            level={group.level}
            summary={
              group.attempts.length === 1
                ? t("examAttemptsCountOne")
                : t("examAttemptsCount").replace("{n}", String(group.attempts.length))
            }
            date={group.attempts[0].completed_at}
            accentClass="text-amber-300"
            defaultOpen={levelIndex === 0}
            panelId={profilePanelId("exam-level", group.level)}
          >
          {group.attempts.map((exam) => (
            <div
              key={exam.session_id}
              className="bg-white/5 border border-white/5 rounded-2xl hover:bg-white/10 transition-all"
            >
              <div className="flex w-full min-w-max items-center justify-between px-6 py-4">
                <div className="flex items-center gap-4">
                  {exam.passed ? (
                    <CheckCircle2
                      size={18}
                      className="text-emerald-300 shrink-0"
                    />
                  ) : (
                    <X size={18} className="text-red-400/70 shrink-0" />
                  )}
                  <div>
                    <p className="flex flex-wrap items-center gap-2 text-white text-sm font-bold">
                      {/* O nível tentado está na gaveta por cima; aqui fica o
                          que distingue esta tentativa das outras do mesmo
                          nível. */}
                      {exam.passed ? t("examPassed") : t("examFailed")}
                      {exam.certified_level &&
                      exam.certified_level !== exam.level
                        ? ` → ${t("certifiedAt")}: ${exam.certified_level}`
                        : ""}
                      {/* O mesmo crachá do ProgressCheckHistorySection: sem
                          ele, uma tentativa aberta pela flag lê-se como um
                          exame a sério, com nível certificado e tudo. */}
                      {exam.demo && (
                        <span className="rounded-full border border-amber-300/30 bg-amber-300/10 px-2 py-0.5 text-[0.625rem] font-black uppercase tracking-widest text-amber-200">
                          {t("progressCheckDemo")}
                        </span>
                      )}
                    </p>
                    <p className="text-white/80 text-xs uppercase tracking-widest font-bold mt-0.5">
                      {exam.percentage.toFixed(1)}% · {exam.cambridge_scale_score}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-3 shrink-0 ml-4">
                  {exam.completed_at && (
                    <span className="text-white/80 text-xs font-bold uppercase tracking-widest">
                      {profileShortDate(exam.completed_at)}
                    </span>
                  )}
                  <button
                    type="button"
                    onClick={() => onToggle(exam.session_id)}
                    aria-expanded={expandedIds.has(exam.session_id)}
                    aria-controls={`exam-feedback-${exam.session_id}`}
                    aria-label={`${expandedIds.has(exam.session_id) ? t("hideFeedback") : t("showFeedback")}: ${exam.level}${exam.completed_at ? ` · ${profileShortDate(exam.completed_at)}` : ""}`}
                    className="min-h-11 min-w-11 p-1.5 rounded-full hover:bg-white/10 transition-colors"
                  >
                    <ChevronDown
                      aria-hidden="true"
                      size={16}
                      className={`text-white/80 transition-transform ${
                        expandedIds.has(exam.session_id) ? "rotate-180" : ""
                      }`}
                    />
                  </button>
                </div>
              </div>
              {expandedIds.has(exam.session_id) && (
                <div id={`exam-feedback-${exam.session_id}`} className="border-t border-white/5">
                  <FeedbackPanel
                    sections={[
                      { label: t("feedbackModuleListening"), pattern: exam.feedback.listening },
                      { label: t("feedbackModuleReading"), pattern: exam.feedback.reading },
                      { label: t("feedbackModuleUseOfEnglish"), pattern: exam.feedback.use_of_english },
                      { label: t("feedbackModuleWriting"), criteria: exam.feedback.writing },
                      { label: t("feedbackModuleSpeaking"), criteria: exam.feedback.speaking },
                    ]}
                  />
                </div>
              )}
            </div>
          ))}
          </ProfileLevelDrawer>
          ))}
        </div>
      )}
    </div>
  );
};
