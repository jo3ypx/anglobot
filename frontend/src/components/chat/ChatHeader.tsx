/**
 * src/components/chat/ChatHeader.tsx
 *
 * Cabeçalho do chat: título (com o nome e o ícone do step nas lições), barra
 * de progresso ou temporizador do módulo, botão de fechar e, por baixo, o
 * conteúdo recebido em `children` (nas lições, a barra de steps da unidade).
 */
import React from "react";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import type { ChatHeaderMode } from "../../types";
import { X, Trophy, Zap } from "lucide-react";
import { lessonStepMeta } from "./lesson/lessonStepMeta";
import { timeRemainingLabel } from "../../lib/timeRemainingLabel";

// ─── TIPOS ────────────────────────────────────────────────────────────────────

/** Props do `ChatHeader`. */
interface ChatHeaderProps {
  /**
   * Título, já na língua da interface. É um nó porque no modo prática o que
   * está a ser praticado vai destacado dentro dele (practiceTitleParts,
   * chatHeaderState.ts).
   */
  title: React.ReactNode;
  /** Modo do chat: decide o layout e o ícone do título. */
  mode?: ChatHeaderMode;
  /** Progresso de 0 a 100 fora das lições. */
  progress?: number;
  /** Mostra a barra de progresso, que aparece mesmo a 0%. */
  showProgress?: boolean;
  /** Step da lição: nome, ícone e cor no título. */
  stepId?: string;
  /** Perguntas já respondidas no step, numerador da barra de progresso da lição. */
  questionCount?: number;
  /** Perguntas do step, denominador da barra de progresso da lição. */
  totalQuestions?: number;
  /** Step concluído: a barra de progresso fica verde. */
  lessonCompleted?: boolean;
  /** Mostra o botão de fechar (X); o cabeçalho não tem botão de voltar. */
  onExit?: () => void;
  /** Conteúdo por baixo do cabeçalho (nas lições, a barra de steps da unidade). */
  children?: React.ReactNode;
  /** Segundos que faltam no módulo; o temporizador ocupa o lugar da barra de progresso. */
  examTimerSeconds?: number;
  /** Duração total do módulo, em segundos; sem ela o temporizador não aparece. */
  examTimerTotal?: number;
  /** Tempo decorrido, de 0 a 100. */
  examTimerProgress?: number;
}

// ─── BARRA DE PROGRESSO (estilo do onboarding) ────────────────────────────────

/** Barra de progresso do cabeçalho, azul por omissão e verde quando concluída. */
const ProgressBar: React.FC<{
  /** De 0 a 100. */
  progress: number;
  /** Pinta a barra de verde e troca o brilho pelo da cor verde. */
  completed?: boolean;
}> = ({ progress, completed }) => (
  <div className="w-full h-3.5 progress-track">
    <div
      className="h-full rounded-full transition-all duration-700 ease-out relative"
      style={{
        width: `${Math.min(progress, 100)}%`,
        background: completed
          ? "linear-gradient(90deg, #10b981 0%, #34d399 100%)"
          : "linear-gradient(90deg, #3b82f6 0%, #6366f1 100%)",
        boxShadow: completed
          ? "0 0 12px rgba(16, 185, 129, 0.5)"
          : "0 0 15px rgba(99, 102, 241, 0.4)",
      }}
    >
      {/* Brilho na ponta da barra. */}
      <div className="absolute right-0 top-0 h-full w-6 bg-white/25 blur-md rounded-full" />
    </div>
  </div>
);

// ─── COMPONENTE ───────────────────────────────────────────────────────────────

/**
 * Escolhe entre dois layouts: o compacto, com o título centrado e maior e só o
 * botão de fechar, quando não há barra nem temporizador; e o normal, com o
 * título numa linha e, por baixo, a barra ou o temporizador encostados ao
 * botão de fechar.
 */
const ChatHeader: React.FC<ChatHeaderProps> = ({
  title,
  mode = "default",
  progress = 0,
  showProgress = true,
  stepId,
  questionCount = 0,
  totalQuestions = 0,
  lessonCompleted = false,
  onExit,
  children,
  examTimerSeconds,
  examTimerTotal,
  examTimerProgress,
}) => {
  const { t } = useTranslation();
  const isLesson = mode === "lesson" && !!stepId;
  const metaRaw = stepId ? lessonStepMeta(stepId) : null;
  const meta = metaRaw ? { ...metaRaw, label: t(metaRaw.labelKey) } : null;

  // Progresso da barra: perguntas respondidas na lição, `progress` nos outros modos.
  const barProgress =
    isLesson && totalQuestions > 0
      ? (questionCount / totalQuestions) * 100
      : progress;

  // A barra aparece mesmo a 0%, como separador visual.
  const showBar = showProgress;
  // O temporizador aparece no exame, no Progress Check e no teste de
  // nivelamento, e só com os segundos e a duração total preenchidos.
  const showExamTimer =
    (mode === "exam" || mode === "progress_check" || mode === "assessment") &&
    examTimerSeconds !== undefined &&
    examTimerTotal;

  // Sem barra nem temporizador: layout compacto, uma linha com o título
  // centrado e maior. Com barra ou temporizador: título em cima e, em baixo,
  // a barra encostada ao botão de fechar.
  const compactMode = !showBar && !showExamTimer;

  // Título dos dois layouts; `large` usa os tamanhos do layout compacto.
  const renderTitle = (large: boolean) => {
    const metaLabelSize = large ? "text-sm" : "text-xs";
    const titleSize = large ? "text-lg" : "text-sm";
    const titleSizeDefault = large ? "text-2xl" : "text-xl";
    const iconSize = large ? 20 : 16;
    const zapSize = large ? 18 : 14;

    if (isLesson && meta) {
      return (
        <div className={large ? "text-center" : ""}>
          <div
            className={`flex items-center gap-1.5 mb-0.5 ${meta.color} ${large ? "justify-center" : ""}`}
          >
            <meta.Icon size={13} aria-hidden="true" />
            <span
              className={`${metaLabelSize} font-black uppercase tracking-[0.25em]`}
            >
              {meta.label}
            </span>
          </div>
          <h1
            className={`text-white font-black ${titleSize} uppercase tracking-tight truncate`}
          >
            {title}
          </h1>
        </div>
      );
    }
    if (mode === "assessment") {
      return (
        <h1
          className={`text-white font-bold ${titleSizeDefault} tracking-tight`}
        >
          {title}
        </h1>
      );
    }
    if (mode === "exam") {
      return (
        <div className="flex items-center gap-2">
          <Trophy size={iconSize} className="text-amber-300 shrink-0" />
          <h1
            className={`text-white font-black ${titleSize} uppercase tracking-tight truncate`}
          >
            {title}
          </h1>
        </div>
      );
    }
    if (mode === "progress_check") {
      return (
        <div className="flex items-center gap-2">
          <Zap size={zapSize} className="text-indigo-300 shrink-0" />
          <h1
            className={`text-white font-black ${titleSize} uppercase tracking-tight truncate`}
          >
            {title}
          </h1>
        </div>
      );
    }
    return (
      <h1 className={`text-white font-bold ${titleSizeDefault} tracking-tight`}>
        {title}
      </h1>
    );
  };

  const closeButton = onExit && (
    <button
      type="button"
      onClick={onExit}
      aria-label={t("close")}
      className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-white/40 bg-white/5 text-white/80 transition-all hover:bg-white/10 hover:text-white active:scale-95"
    >
      <X size={18} aria-hidden="true" />
    </button>
  );

  if (compactMode) {
    return (
      <header
        className={`w-full shrink-0 ${(mode === "exam" || mode === "progress_check") ? "mb-3" : "mb-4"} border border-white/15 rounded-2xl bg-[rgba(10,14,26,0.55)] backdrop-blur-xl px-4 py-4`}
      >
        {/* Grelha 1fr/auto/1fr: título ao centro, X à direita. */}
        <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-4">
          <div />
          <div className="flex items-center justify-center gap-3">
            {renderTitle(true)}
          </div>
          <div className="flex justify-end">{closeButton}</div>
        </div>
        {children}
      </header>
    );
  }

  return (
    <header
      className={`w-full shrink-0 ${showExamTimer ? "mb-3" : "mb-4"} border border-white/15 rounded-2xl bg-[rgba(10,14,26,0.55)] backdrop-blur-xl px-4 py-3`}
    >
      {/* Linha do título. */}
      <div className="mb-3">{renderTitle(false)}</div>

      {/* ── Linha de baixo: barra de progresso ou temporizador, encostada ao botão de fechar ── */}
      <div className="flex items-center gap-3">
        {showExamTimer ? (
          <div className="flex-1 min-w-0 space-y-1">
            <div className="flex items-center justify-between px-1">
              {/* amber-200: contraste AAA sobre o fundo do cabeçalho. */}
              <span aria-hidden="true" className="text-xs font-black uppercase tracking-widest text-amber-200">
                {t("timeRemaining")}
              </span>
              <span className="sr-only">{timeRemainingLabel(examTimerSeconds!, t)}</span>
              <span
                aria-hidden="true"
                className={`text-xs font-black tabular-nums ${
                  examTimerSeconds! < 300
                    ? "text-red-300 animate-pulse"
                    : "text-white/80"
                }`}
              >
                {Math.floor(examTimerSeconds! / 60)
                  .toString()
                  .padStart(2, "0")}
                :{(examTimerSeconds! % 60).toString().padStart(2, "0")}
              </span>
            </div>
            <div className="w-full h-3.5 progress-track">
              <div
                className="h-full rounded-full transition-all duration-1000 ease-linear relative"
                style={{
                  width: `${Math.min(examTimerProgress ?? 0, 100)}%`,
                  background:
                    examTimerSeconds! < 300
                      ? "linear-gradient(90deg, #ef4444 0%, #f97316 100%)"
                      : "linear-gradient(90deg, #f59e0b 0%, #eab308 100%)",
                  boxShadow:
                    examTimerSeconds! < 300
                      ? "0 0 12px rgba(239, 68, 68, 0.5)"
                      : "0 0 12px rgba(245, 158, 11, 0.4)",
                }}
              >
                <div className="absolute right-0 top-0 h-full w-6 bg-white/25 blur-md rounded-full" />
              </div>
            </div>
          </div>
        ) : showBar ? (
          <div className="flex-1 min-w-0">
            <ProgressBar progress={barProgress} completed={lessonCompleted} />
          </div>
        ) : (
          <div className="flex-1" />
        )}

        {closeButton}
      </div>
      {children}
    </header>
  );
};

export default ChatHeader;
