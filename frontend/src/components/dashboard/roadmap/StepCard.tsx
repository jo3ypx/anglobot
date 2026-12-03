/**
 * src/components/dashboard/roadmap/StepCard.tsx
 *
 * Cartão de um step da lição no roadmap: ícone, nome e descrição, botão para
 * começar ou rever, e o botão do conteúdo do step (StepContentModal), com
 * ponto de notificação enquanto não foi visto.
 */

import React, { useState } from "react";
import { BookOpen, Lock, Play } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { lessonStepMeta } from "../../chat/lesson/lessonStepMeta";
import {
  STEP_CONFIG,
  type StepStatus,
} from "./roadmapUtils";
import { NotificationDot } from "./NotificationDot";
import { StepContentModal } from "./StepContentModal";

/* ─── COMPONENTE ─────────────────────────────────────────────────────────────── */

/**
 * Cartão de um step de uma unidade, com o número, o nome, a descrição e os
 * botões do step. Um step sem entrada em `STEP_CONFIG` não é desenhado.
 */
export const StepCard: React.FC<{
  /** Id do step, a chave de `STEP_CONFIG` e de `lessonStepMeta`. */
  step: string;
  /** Número do step contado desde o início do nível, mostrado no cartão. */
  globalStepNumber: number;
  /** Título da unidade a que o step pertence, passado aos modais. */
  unitTitle: string;
  /** Concluído, actual ou trancado; decide as cores e os botões. */
  status: StepStatus;
  /** Começa a lição do step de raiz. */
  onStart: () => void;
  /** Reabre a lição em modo só de leitura, com a conversa gravada. */
  onReview: () => void;
  /** Código da unidade, usado nas chaves "unidade:recurso" e nos modais. */
  unitCode?: string;
  /** Variante do inglês da conta, passada aos modais. */
  variant?: string;
  /** Chaves "unidade:recurso" já abertas, que tiram o ponto de notificação do botão. */
  viewedResourceKeys?: Set<string>;
  /** Avisa que um recurso foi aberto, para ficar gravado como visto. */
  onResourceOpened?: (resourceKey: string) => void;
}> = ({
  step,
  globalStepNumber,
  unitTitle,
  status,
  onStart,
  onReview,
  unitCode,
  variant,
  viewedResourceKeys,
  onResourceOpened,
}) => {
  const { t } = useTranslation();
  // O modal do conteúdo do step.
  const [showContent, setShowContent] = useState(false);
  const cfg = STEP_CONFIG[step];
  if (!cfg) return null;

  const isCompleted = status === "completed";
  const isCurrent = status === "current";
  const isLocked = status === "locked";

  // Visto por recurso, não por step: a chave é `<unidade>:<recurso>`, por isso
  // um step com mais do que um botão de material teria um ponto por botão. Hoje
  // cada step concluído mostra um só botão — o do conteúdo —, e por isso o
  // ponto coincide com o par unidade/step.
  const isResourceSeen = (resourceKey: string): boolean =>
    !!unitCode && (viewedResourceKeys?.has(`${unitCode}:${resourceKey}`) ?? false);

  const label = t(cfg.labelKey);
  const description = t(cfg.descriptionKey);

  /** Ícone do step, desenhado em marca de água e dentro do medalhão. */
  const { Icon } = lessonStepMeta(step);
  const icon = <Icon size={32} />;

  return (
    <div
      className={`w-full p-10 rounded-[2.5rem] border backdrop-blur-md relative overflow-hidden transition-all duration-500 shadow-[inset_0_1px_0_rgba(255,255,255,0.08)] group
      ${isCompleted ? "bg-[#2A2D3E]/30 border-emerald-500/20 opacity-90" : ""}
      ${isCurrent ? "bg-[#2A2D3E]/60 border-indigo-400/40 shadow-[0_20px_50px_rgba(99,102,241,0.1)]" : ""}
      ${isLocked ? "bg-black/20 border-white/5 opacity-40" : ""}
    `}
    >
      <div className="absolute top-0 right-0 p-8 opacity-[0.04] group-hover:opacity-[0.07] transition-opacity pointer-events-none">
        {icon}
      </div>

      <div className="flex flex-col items-center text-center gap-5 relative z-10">
        <div
          className={`w-20 h-20 rounded-[1.8rem] flex items-center justify-center transition-all duration-500 shadow-inner
          ${isCompleted ? "bg-emerald-500/15 text-emerald-200" : ""}
          ${isCurrent ? `${cfg.bgSoft} ${cfg.color} shadow-lg` : ""}
          ${isLocked ? "bg-white/5 text-white/80" : ""}
        `}
        >
          {isLocked ? <Lock size={36} className="text-white/80" /> : icon}
        </div>

        <div className="flex flex-col items-center gap-1">
          {/* Trancado, o <h3> diz "Locked" e é esta linha que nomeia o step. */}
          {isLocked && (
          <span
            className={`text-xs font-black uppercase tracking-[0.3em] ${
              isCompleted
                ? "text-emerald-300"
                : isCurrent
                  ? cfg.color
                  : "text-white/80"
            }`}
          >
            {label}
          </span>
          )}
          <span className="text-white/80 text-xs font-bold uppercase tracking-widest">
            {t("lessonNumberLabel").replace("{number}", String(globalStepNumber))}
          </span>
        </div>

        <div>
          <h3
            className={`text-2xl md:text-3xl font-bold ${isLocked ? "text-gray-400" : "text-white"}`}
          >
            {isLocked ? t("lessonLocked") : label}
          </h3>
          {!isLocked ? (
            <p className="text-white/80 text-sm mt-2 max-w-xs mx-auto leading-relaxed">
              {description}
            </p>
          ) : (
            <p className="text-gray-400 text-sm mt-2">
              {t("completePreviousLesson")}
            </p>
          )}
        </div>

        {isCompleted && (
          <div className="flex flex-wrap justify-center gap-3 pt-2">
            <button
              onClick={onReview}
              className="px-8 py-3 bg-white/10 border border-white/40 text-white font-bold rounded-xl hover:bg-white hover:text-black transition-all text-xs uppercase tracking-widest active:scale-95"
            >
              {t("reviewLesson")}
            </button>
            {/* O conteúdo que o step ensinou (fichas, texto, conversas com o
                áudio), num só modal para todos os steps. Na Introduction o
                modal só traz os *can do* da unidade, por isso o botão diz
                isso em vez de prometer o conteúdo de uma lição. */}
            <button
              type="button"
              onClick={() => {
                setShowContent(true);
                if (!isResourceSeen(`content:${step}`)) onResourceOpened?.(`content:${step}`);
              }}
              className="relative flex items-center gap-2 rounded-xl border border-indigo-400/30 bg-indigo-500/20 px-8 py-3 text-xs font-bold uppercase tracking-widest text-indigo-200 transition-all hover:bg-indigo-700 hover:text-white active:scale-95"
            >
              {!isResourceSeen(`content:${step}`) && <NotificationDot />}
              <BookOpen size={15} aria-hidden="true" />{" "}
              {t(step === "lesson_intro" ? "stepContentButtonIntro" : "stepContentButton")}
            </button>
          </div>
        )}

        {isCurrent && (
          <button
            onClick={onStart}
            className="px-12 py-4 bg-white text-black font-black rounded-xl hover:bg-indigo-400 hover:text-white transition-all shadow-xl uppercase text-xs tracking-widest active:scale-95 flex items-center gap-2 mt-2"
          >
            <Play size={14} fill="currentColor" /> {t("startLesson")}
          </button>
        )}

        {isLocked && <Lock className="text-gray-400 mt-2" size={32} aria-hidden="true" />}
      </div>

      {unitCode && (
        <StepContentModal
          isOpen={showContent}
          onClose={() => setShowContent(false)}
          unitCode={unitCode}
          unitTitle={unitTitle}
          step={step}
          stepLabel={label}
          variant={variant ?? "UK"}
        />
      )}

    </div>
  );
};
