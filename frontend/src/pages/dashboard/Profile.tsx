/**
 * src/pages/dashboard/Profile.tsx
 *
 * Página de perfil: cabeçalho (avatar, nome, nível, @username), interesses,
 * métricas de estudo, marcos, lições concluídas, histórico de exames e de
 * Progress Checks, e definições.
 */
import React, { useState } from "react";
import PageTransition from "../../components/transitions/PageTransition";
import PageHeader from "../../components/dashboard/PageHeader";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { getActiveLanguage } from "../../i18n/language";
import { useProfile } from "../../hooks/dashboard/profile/useProfile";
import { useAvatarUpload } from "../../hooks/dashboard/profile/useAvatarUpload";
import { useInterests } from "../../hooks/dashboard/profile/useInterests";
import { useExamHistory } from "../../hooks/dashboard/profile/useExamHistory";
import { useMetrics, formatStudyTime } from "../../hooks/dashboard/profile/useMetrics";
import { ProfileSettingsModal } from "../../components/dashboard/profile/settings/ProfileSettingsModal";
import { AlertModal } from "../../components/common/AlertModal";
import { UserAvatar } from "../../components/common/UserAvatar";
import { ExamHistorySection } from "../../components/dashboard/profile/ExamHistorySection";
import { CompletedLessonsSection } from "../../components/dashboard/profile/CompletedLessonsSection";
import { ProgressCheckHistorySection } from "../../components/dashboard/profile/ProgressCheckHistorySection";
import { InfoTile, InfoToggle } from "../../components/dashboard/profile/InfoTile";
import {
  Pencil,
  Brain,
  GraduationCap,
  Star,
  Settings as SettingsIcon,
  X,
  Flame,
  CheckCircle2,
  Plus,
  Clock,
  Target,
} from "lucide-react";
import { interestLabel } from "../../lib/interestLabels";
import { AVATAR_TYPES } from "../../lib/avatarFile";
import { interestsMissingText } from "../../lib/interestsRule";

/** A página de perfil: o cabeçalho do aluno e as secções todas por baixo dele. */
const Profile: React.FC = () => {
  const { t } = useTranslation();
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);

  const {
    profile,
    profileLoading,
    availableInterests,
    activeVariant,
    currentVoice,
    setProfile,
    setCurrentVoice,
    fullName,
    memberSince,
  } = useProfile();

  const { examHistory, progressCheckHistory, historyLoading } =
    useExamHistory();
  // Ids dos resultados de exame e de Progress Check com o feedback aberto
  // (vários podem estar abertos ao mesmo tempo).
  const [expandedExamFeedback, setExpandedExamFeedback] = useState<Set<number>>(new Set());
  const [expandedPcFeedback, setExpandedPcFeedback] = useState<Set<number>>(new Set());
  // Lições concluídas com o resumo aberto ("unit_code:step_id").
  const [expandedSteps, setExpandedSteps] = useState<string[]>([]);
  // O ⓘ aberto nos indicadores (um de cada vez), ou null.
  const [openInfo, setOpenInfo] = useState<string | null>(null);
  const toggleInfo = (id: string) => setOpenInfo((current) => (current === id ? null : id));
  const toggleStepFeedback = (key: string) =>
    setExpandedSteps((prev) => (prev.includes(key) ? prev.filter((item) => item !== key) : [...prev, key]));
  const toggleExamFeedback = (id: number) =>
    setExpandedExamFeedback((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  const togglePcFeedback = (id: number) =>
    setExpandedPcFeedback((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  const {
    totalStudySeconds,
    averageAccuracy,
    timeToLevelUp,
    milestones,
    metricsLoading,
  } = useMetrics(activeVariant);

  const { avatarUploading, avatarError, fileInputRef, handleAvatarChange } =
    useAvatarUpload(profile, setProfile);

  const {
    editInterests,
    savingInterests,
    interestsSaved,
    setInterestsSaved,
    interestsSaveFailed,
    setInterestsSaveFailed,
    interestsError,
    toggleInterest,
    handleSaveInterests,
  } = useInterests(profile?.interests ?? [], setProfile);

  const interestsHint = interestsMissingText(editInterests.length, t);
  const level = profile?.cefr_level ?? "A1";
  const username = profile?.username ?? "";
  // As três faixas do QECR: A Básico, B Independente, C Proficiente.
  const cefrDesc = level.startsWith("A")
    ? t("basicUser")
    : level.startsWith("B")
      ? t("independentUser")
      : t("proficientUser");

  return (
    <PageTransition>
      <div className="w-full mt-4 lg:mt-10 pb-20">
        {/* Mesmo recuo lateral das restantes páginas do dashboard, para os
            cabeçalhos começarem todos na mesma coluna. */}
        <div className="w-full px-6 md:px-12 max-w-7xl mx-auto">
          <PageHeader title={t("profile")} description={t("profileDesc")} />
        </div>

        <div className="flex flex-col items-center gap-8 w-full max-w-4xl mx-auto px-4 mt-12 md:mt-8">
          {/* ── Cabeçalho ────────────────────────────────────────────────── */}
          <div className="relative w-full flex flex-col items-center">
            {/* Em fluxo nos ecrãs estreitos, encostado à direita e por cima da
                fotografia; só a partir de `md` é que passa a flutuar no canto,
                onde há largura para não a cobrir. */}
            <button
              onClick={() => setIsSettingsOpen(true)}
              className="self-end mb-4 md:absolute md:top-0 md:right-0 md:mb-0 flex items-center gap-3 px-5 py-3 bg-[#2A2D3E]/80 border border-white/40 rounded-2xl text-white/80 hover:text-white transition-all backdrop-blur-md shadow-xl z-20 group"
            >
              <span className="text-xs font-black uppercase tracking-widest italic text-indigo-200">
                {t("settings")}
              </span>
              <SettingsIcon
                size={18}
                className="group-hover:rotate-90 transition-transform duration-500 text-indigo-200"
              />
            </button>

            <div className="relative group mb-6 z-10">
              <div className="w-36 h-36 md:w-44 md:h-44 rounded-full bg-[#2A2D3E]/60 border border-white/10 overflow-hidden backdrop-blur-md shadow-[inset_0_1px_0_rgba(255,255,255,0.08)] transition-transform group-hover:scale-105">
                {profileLoading ? (
                  <div className="w-full h-full bg-white/5 animate-pulse" />
                ) : (
                  <UserAvatar
                    src={profile?.avatar}
                    firstName={profile?.first_name}
                    lastName={profile?.last_name}
                    username={profile?.username}
                    alt={fullName || t("studentFallbackName")}
                    initialsClassName="text-5xl md:text-6xl"
                  />
                )}
              </div>
              <button
                onClick={() => fileInputRef.current?.click()}
                disabled={avatarUploading}
                className="absolute bottom-1 right-1 md:bottom-2 md:right-2 w-10 h-10 md:w-12 md:h-12 bg-white text-black rounded-full flex items-center justify-center shadow-lg hover:scale-110 transition-all disabled:opacity-50"
                title={t("editPhoto")}
                aria-label={t("editPhoto")}
              >
                {avatarUploading ? (
                  <span className="w-4 h-4 border-2 border-black/30 border-t-black rounded-full animate-spin" />
                ) : (
                  <Pencil size={18} />
                )}
              </button>
              <input
                ref={fileInputRef}
                type="file"
                accept={AVATAR_TYPES.join(",")}
                className="hidden"
                onChange={handleAvatarChange}
                aria-label={t("editPhoto")}
              />
            </div>
            {/* O aviso do avatar (tipo, tamanho ou envio falhado): região viva,
                lida quando aparece. */}
            <p role="alert" className="mb-4 min-h-0 max-w-xs text-center text-sm font-bold text-red-300 empty:hidden">
              {avatarError ? t(avatarError) : ""}
            </p>

            <div className="text-center space-y-3">
              <h2 className="text-4xl md:text-5xl font-black text-white italic uppercase tracking-tighter">
                {profileLoading ? (
                  <span className="inline-block w-48 h-10 bg-white/5 rounded-xl animate-pulse" />
                ) : (
                  fullName || t("studentFallbackName")
                )}
              </h2>
              <div className="inline-flex items-center px-5 py-2 bg-indigo-500/10 border border-indigo-500/20 rounded-full">
                <GraduationCap size={16} className="text-indigo-300 mr-2" />
                <span className="text-indigo-300 font-black uppercase tracking-[0.15em] text-xs">
                  {t("cefrLevelBadge").replace("{level}", level)} • {cefrDesc}
                </span>
              </div>
              {username && !profileLoading && (
                <p className="block w-fit mx-auto text-indigo-200 text-sm font-bold tracking-widest bg-indigo-950/40 border border-indigo-400/20 rounded-full px-3 py-1">
                  @{username}
                </p>
              )}
              {memberSince && !profileLoading && (
                <p className="text-white/80 text-xs font-bold uppercase tracking-[0.2em]">
                  {t("memberSince")} {memberSince}
                </p>
              )}
            </div>
          </div>

          {/* ── Interesses ───────────────────────────────────────────────── */}
          <div className="profile-section">
            <div className="flex items-center gap-3">
              <Star size={24} className="text-amber-300" />
              <h3 className="text-xl font-bold italic uppercase tracking-tighter">
                {t("myInterests")}
              </h3>
            </div>
            <div className="flex flex-wrap gap-3 md:gap-4">
              {editInterests.length > 0 ? (
                editInterests.map((slug) => {
                  const meta = availableInterests.find((i) => i.slug === slug);
                  return (
                    <button
                      key={slug}
                      onClick={() => toggleInterest(slug)}
                      title={t("removeInterest")}
                      aria-label={`${t("removeInterest")}: ${interestLabel(slug, meta?.label, t)}`}
                      className="min-h-11 min-w-11 group flex items-center gap-2 px-5 py-2.5 bg-indigo-500/10 border border-indigo-500/20 hover:bg-red-500/10 hover:border-red-500/30 rounded-2xl text-xs font-bold text-indigo-100/80 hover:text-red-300 transition-all"
                    >
                      <span>#{interestLabel(slug, meta?.label, t)}</span>
                      <X
                        size={12}
                        className="opacity-0 group-hover:opacity-100 transition-opacity"
                      />
                    </button>
                  );
                })
              ) : (
                <p className="text-white/80 text-sm">{t("noInterestsYet")}</p>
              )}
            </div>
            {availableInterests.length > 0 && (
              <div className="space-y-3">
                <p className="text-white/80 text-xs font-black uppercase tracking-[0.2em]">
                  {t("addInterests")}
                </p>
                <div className="flex flex-wrap gap-2">
                  {availableInterests
                    .filter((i) => !editInterests.includes(i.slug))
                    .map((interest) => (
                      <button
                        key={interest.slug}
                        onClick={() => toggleInterest(interest.slug)}
                        className="min-h-11 min-w-11 flex items-center gap-1.5 px-4 py-2 bg-white/5 border border-white/40 hover:bg-indigo-500/10 hover:border-indigo-500/30 rounded-2xl text-xs font-bold text-white/80 hover:text-indigo-300 transition-all"
                      >
                        <Plus size={12} />
                        {interestLabel(interest.slug, interest.label, t)}
                      </button>
                    ))}
                </div>
              </div>
            )}
            {/* "Escolhe pelo menos 2" e o erro do servidor, ligados ao botão. */}
            <p id="interests-hint" aria-live="polite" className="text-sm font-bold text-amber-200 empty:hidden">
              {interestsError ? t(interestsError) : interestsHint}
            </p>
            {(interestsSaved ||
              JSON.stringify(editInterests.slice().sort()) !==
                JSON.stringify((profile?.interests ?? []).slice().sort())) && (
              <button
                onClick={handleSaveInterests}
                aria-describedby="interests-hint"
                disabled={savingInterests || interestsSaved || interestsHint !== ""}
                className={`w-full py-4 font-black rounded-2xl uppercase text-xs tracking-[0.2em] transition-all active:scale-95 ${
                  interestsSaved
                    ? "bg-emerald-800 text-white"
                    : "bg-indigo-700 hover:bg-indigo-700 disabled:opacity-50 text-white"
                }`}
              >
                {savingInterests
                  ? t("saving")
                  : interestsSaved
                    ? t("saved")
                    : t("saveChanges")}
              </button>
            )}
          </div>

          {/* ── Indicadores ───────────────────────────────────────────────
              Cada cartão tem o ⓘ que troca o número pela explicação (InfoTile);
              só um aberto de cada vez. */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6 w-full">
            <InfoTile
              id="total-words"
              open={openInfo === "total-words"}
              onToggle={() => toggleInfo("total-words")}
              label={t("totalWords")}
              info={t("totalWordsInfo")}
              icon={
                <div className="w-14 h-14 md:w-16 md:h-16 rounded-2xl bg-indigo-500/10 flex items-center justify-center border border-indigo-500/10 group-hover:scale-110 transition-transform">
                  <Brain className="text-indigo-300" size={28} aria-hidden="true" />
                </div>
              }
              value={
                profileLoading ? (
                  <span className="inline-block w-16 h-9 bg-white/5 rounded-xl animate-pulse" />
                ) : (
                  (profile?.total_words ?? 0)
                )
              }
            />
            <InfoTile
              id="day-streak"
              open={openInfo === "day-streak"}
              onToggle={() => toggleInfo("day-streak")}
              label={t("dayStreak")}
              info={t("dayStreakInfo")}
              icon={
                <div className="w-14 h-14 md:w-16 md:h-16 rounded-2xl bg-amber-500/10 flex items-center justify-center border border-amber-500/10 group-hover:scale-110 transition-transform">
                  <Flame className="text-amber-300" size={28} aria-hidden="true" />
                </div>
              }
              value={
                profileLoading ? (
                  <span className="inline-block w-12 h-9 bg-white/5 rounded-xl animate-pulse" />
                ) : (
                  (profile?.day_streak ?? 0)
                )
              }
            />
            <InfoTile
              id="study-time"
              open={openInfo === "study-time"}
              onToggle={() => toggleInfo("study-time")}
              label={t("studyTime")}
              info={t("studyTimeInfo")}
              icon={
                <div className="w-14 h-14 md:w-16 md:h-16 rounded-2xl bg-emerald-500/10 flex items-center justify-center border border-emerald-500/10 group-hover:scale-110 transition-transform">
                  <Clock className="text-emerald-300" size={28} aria-hidden="true" />
                </div>
              }
              value={
                metricsLoading ? (
                  <span className="inline-block w-16 h-9 bg-white/5 rounded-xl animate-pulse" />
                ) : (
                  formatStudyTime(totalStudySeconds)
                )
              }
            />
            {/* Taxa de acerto média; "—" enquanto não há notas. */}
            <InfoTile
              id="average-accuracy"
              open={openInfo === "average-accuracy"}
              onToggle={() => toggleInfo("average-accuracy")}
              label={t("averageAccuracy")}
              info={t("averageAccuracyInfo")}
              icon={
                <div className="w-14 h-14 md:w-16 md:h-16 rounded-2xl bg-sky-500/10 flex items-center justify-center border border-sky-500/10 group-hover:scale-110 transition-transform">
                  <Target className="text-sky-300" size={28} aria-hidden="true" />
                </div>
              }
              value={
                metricsLoading ? (
                  <span className="inline-block w-16 h-9 bg-white/5 rounded-xl animate-pulse" />
                ) : averageAccuracy === null ? (
                  "—"
                ) : (
                  `${averageAccuracy.toFixed(0)}%`
                )
              }
            />
          </div>

          {/* ── Lições concluídas ─────────────────────────────────────────── */}
          <CompletedLessonsSection
            units={profile?.completed_units_detail ?? []}
            loading={profileLoading}
            infoOpen={openInfo === "completed-lessons"}
            onToggleInfo={() => toggleInfo("completed-lessons")}
            expandedKeys={expandedSteps}
            onToggle={toggleStepFeedback}
            variant={activeVariant}
          />

          {/* ── Exames de Nível ────────────────────────────────────────────── */}
          <ExamHistorySection
            examHistory={examHistory}
            loading={historyLoading}
            infoOpen={openInfo === "level-exams"}
            onToggleInfo={() => toggleInfo("level-exams")}
            expandedIds={expandedExamFeedback}
            onToggle={toggleExamFeedback}
          />

          {/* ── Progress Checks ────────────────────────────────────────────── */}
          <ProgressCheckHistorySection
            progressCheckHistory={progressCheckHistory}
            loading={historyLoading}
            infoOpen={openInfo === "progress-checks"}
            onToggleInfo={() => toggleInfo("progress-checks")}
            expandedIds={expandedPcFeedback}
            onToggle={togglePcFeedback}
          />

          {/* ── Tempo até subir de nível ─────────────────────────────────────
              Tempo entre subidas de nível (só com pelo menos uma subida). */}
          {!metricsLoading && timeToLevelUp.length > 0 && (
            <div className="profile-section">
              <InfoToggle
                id="time-to-level-up"
                metric={t("timeToLevelUp")}
                info={t("timeToLevelUpInfo")}
                open={openInfo === "time-to-level-up"}
                onToggle={() => toggleInfo("time-to-level-up")}
                trailing={
                  <span className="ml-auto px-3 py-1 bg-sky-500/10 border border-sky-500/20 rounded-full text-sky-300 text-xs font-black uppercase tracking-widest">
                    {timeToLevelUp.length}
                  </span>
                }
              >
                <Target size={24} className="text-sky-300" aria-hidden="true" />
                <h3 className="text-xl font-bold italic uppercase tracking-tighter">
                  {t("timeToLevelUp")}
                </h3>
              </InfoToggle>
              <div className="space-y-3">
                {timeToLevelUp.map((entry, idx) => (
                  <div
                    key={`${entry.level}-${entry.completed_at}`}
                    className="flex items-center justify-between px-6 py-4 bg-white/5 border border-white/5 rounded-2xl"
                  >
                    <p className="text-white text-sm font-bold">
                      {t("reachedLevel").replace("{level}", entry.level)}
                    </p>
                    <span className="text-white/80 text-xs font-bold uppercase tracking-widest shrink-0 ml-4">
                      {entry.days_since_previous !== null
                        ? `${entry.days_since_previous} ${
                            entry.days_since_previous === 1 ? t("daySingular") : t("dayPlural")
                          }`
                        : idx === 0
                          ? t("sinceJoining")
                          : ""}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* ── Marcos ───────────────────────────────────────────────────────
              Marcos alcançados, com a data. */}
          {!metricsLoading && milestones.length > 0 && (
            <div className="profile-section">
              <InfoToggle
                id="milestones"
                metric={t("milestones")}
                info={t("milestonesInfo")}
                open={openInfo === "milestones"}
                onToggle={() => toggleInfo("milestones")}
                trailing={
                  <span className="ml-auto px-3 py-1 bg-emerald-500/10 border border-emerald-500/20 rounded-full text-emerald-300 text-xs font-black uppercase tracking-widest">
                    {milestones.length}
                  </span>
                }
              >
                <CheckCircle2 size={24} className="text-emerald-300" aria-hidden="true" />
                <h3 className="text-xl font-bold italic uppercase tracking-tighter">
                  {t("milestones")}
                </h3>
              </InfoToggle>
              <div className="space-y-3">
                {milestones.map((m) => {
                  const label =
                    m.type === "level_reached"
                      ? t("reachedLevel").replace("{level}", m.level ?? "")
                      : m.type === "first_exam_passed"
                        ? t("milestoneFirstExam")
                        : m.type === "first_unit_completed"
                          ? t("milestoneFirstUnit")
                          : t("milestoneFirstLesson");
                  return (
                    <div
                      key={`${m.type}-${m.date}`}
                      className="flex items-center justify-between px-6 py-4 bg-white/5 border border-white/5 rounded-2xl"
                    >
                      <p className="text-white text-sm font-bold">{label}</p>
                      <span className="text-white/80 text-xs font-bold uppercase tracking-widest shrink-0 ml-4">
                        {new Date(m.date).toLocaleDateString(
                          getActiveLanguage(),
                          { day: "numeric", month: "short", year: "numeric" },
                        )}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </div>

      <ProfileSettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        profile={profile}
        setProfile={setProfile}
        activeVariant={activeVariant}
        currentVoice={currentVoice}
        setCurrentVoice={setCurrentVoice}
      />

      {/* Alerta de sucesso dos interesses: abre ao gravar e fecha com o
          clique do utilizador. */}
      <AlertModal
        isOpen={interestsSaved}
        onClose={() => setInterestsSaved(false)}
        title={t("interestsSavedModalTitle")}
        body={t("interestsSavedModalBody")}
        labelledBy="interests-saved-modal-title"
        variant="success"
      />
      <AlertModal
        isOpen={interestsSaveFailed}
        onClose={() => setInterestsSaveFailed(false)}
        title={t("saveFailedModalTitle")}
        body={t("saveFailedModalBody")}
        labelledBy="interests-save-failed-modal-title"
      />
    </PageTransition>
  );
};

export default Profile;
