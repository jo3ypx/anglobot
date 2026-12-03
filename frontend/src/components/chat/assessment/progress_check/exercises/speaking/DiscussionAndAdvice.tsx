/**
 * src/components/chat/assessment/progress_check/exercises/speaking/DiscussionAndAdvice.tsx
 *
 * Speaking do Progress Check (exercise_type "discussion_and_advice"). Part
 * A: discutir uma lista de tópicos à volta de uma pergunta central, numa
 * única resposta falada. Part B: escolher um perfil e dar conselhos sobre
 * ele. As respostas ficam em "{exerciseNumber}-A-1" e
 * "{exerciseNumber}-B-1", as chaves que a pontuação do Speaking lê.
 *
 * A transcrição de cada parte fica no ecrã até o aluno confirmar, e o relógio
 * de cada parte é um guia: esgotado, avisa e não bloqueia — o limite duro é o
 * relógio do módulo, contado no servidor.
 */

import React, { useState, useCallback } from "react";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { SpeechToTextField } from "../../../shared/ui/SpeechToTextField";
import { ExerciseTimer } from "../../../shared/ui/ExerciseTimer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { ExerciseTimeUpNotice } from "../../../shared/ui/ExerciseTimeUpNotice";
import { SpidergramCard } from "../../../shared/ui/SpidergramCard";
import type { ProgressCheckSpokenViewProps } from "../../exerciseProps";

/** Conteúdo deste tipo de exercício, como vem do servidor. */
export interface DiscussionAndAdviceContent {
  /** Enunciado da Part A; a parte depois de " — " serve de título ao spidergram. */
  part_a_instructions: string;
  /** Tópicos à volta da pergunta central da Part A. */
  part_a_topics: string[];
  /** Enunciado da Part B. */
  part_b_instructions: string;
  /** Perfis entre os quais se escolhe um para aconselhar. */
  part_b_profiles: string[];
}

/**
 * Mostra uma parte de cada vez: a Part A com o spidergram e uma resposta
 * falada, e depois a Part B, onde se escolhe um perfil antes de responder.
 * Cada parte tem o seu temporizador de 2 minutos.
 */
export const DiscussionAndAdvice: React.FC<ProgressCheckSpokenViewProps<DiscussionAndAdviceContent>> = ({
  exerciseNumber,
  content,
  sessionId,
  answers,
  onSelect,
  onComplete,
}) => {
  const { t } = useTranslation();
  const [part, setPart] = useState<"A" | "B">("A");
  const [selectedProfile, setSelectedProfile] = useState<number | null>(null);
  const [isLocked, setIsLocked] = useState(false);
  // A transcrição de cada parte chegou e espera confirmação: sem este
  // passo a parte mudava antes de o aluno ler o que ficou escrito.
  const [readyA, setReadyA] = useState(false);
  const [readyB, setReadyB] = useState(false);

  const keyA = `${exerciseNumber}-A-1`;
  const keyB = `${exerciseNumber}-B-1`;
  const keyProfile = `${exerciseNumber}-B-profile`;

  // O aviso é da parte que acabou, e não do exercício: sem o repor, a Part B
  // nascia a dizer que o tempo tinha acabado.
  const advanceA = useCallback(() => {
    setIsLocked(false);
    setPart("B");
  }, []);

  return (
    <div className="space-y-5">
      {part === "A" && (
        <div className="space-y-4">
          <StickyExerciseBar className="flex items-center justify-end gap-2">
            <ExerciseTimer
              durationSeconds={120}
              resetKey={`${exerciseNumber}-A`}
              onExpire={() => setIsLocked(true)}
            />
          </StickyExerciseBar>
          {isLocked && <ExerciseTimeUpNotice guide />}

          <p className="text-white/80 text-sm">{content.part_a_instructions}</p>

          <div className="exercise-block p-5 space-y-3">
            {/* Part A: a pergunta central e os tópicos à volta, no mesmo
                SpidergramCard do Collaborative Task do exame. */}
            {content.part_a_topics?.length > 0 ? (
              <SpidergramCard
                title={
                  content.part_a_instructions.includes(" — ")
                    ? content.part_a_instructions.split(" — ").slice(1).join(" — ").trim()
                    : content.part_a_instructions
                }
                bullets={content.part_a_topics}
              />
            ) : null}
            <SpeechToTextField
              value={answers[keyA] ?? ""}
              onChange={(val) => onSelect(keyA, val)}
              sessionId={sessionId}
              questionKey={keyA}
              onTranscriptReady={() => setReadyA(true)}
              // Transcrição no endpoint do Progress Check (a sessão é uma
              // ProgressCheckSession).
              endpoint="/api/progress-check/speaking/transcribe/"
            />
            {readyA && (
              <div className="space-y-2">
                <p className="text-sm text-white/80">{t("spokenRecordAgainHint")}</p>
                <button
                  type="button"
                  onClick={advanceA}
                  className="min-h-11 w-full rounded-2xl bg-indigo-700 px-6 text-xs font-black uppercase tracking-widest text-white transition-all hover:bg-indigo-800 active:scale-95"
                >
                  {t("spokenFinishPart")}
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {part === "B" && (
        <div className="space-y-4">
          <StickyExerciseBar className="flex items-center justify-end gap-2">
            <ExerciseTimer
              durationSeconds={180}
              resetKey={`${exerciseNumber}-B`}
              onExpire={() => setIsLocked(true)}
            />
          </StickyExerciseBar>
          {isLocked && <ExerciseTimeUpNotice guide />}

          <p className="text-white/80 text-sm">{content.part_b_instructions}</p>

          <div className="exercise-block p-4 space-y-2">
            {(content.part_b_profiles ?? []).map((profile, i) => (
              <button
                key={i}
                onClick={() => {
                  setSelectedProfile(i);
                  onSelect(keyProfile, profile);
                }}
                className={`w-full text-left px-4 py-3 rounded-xl border transition-all text-base ${
                  selectedProfile === i
                    ? "bg-indigo-500/30 border-indigo-400/60 text-white"
                    : "bg-white/5 border-white/40 text-white/80 hover:bg-white/10 hover:border-white/40"
                }`}
              >
                {profile}
              </button>
            ))}
          </div>

          <div className="exercise-block p-5 space-y-3">
            <SpeechToTextField
              value={answers[keyB] ?? ""}
              onChange={(val) => onSelect(keyB, val)}
              sessionId={sessionId}
              questionKey={keyB}
              onTranscriptReady={() => setReadyB(true)}
              disabled={selectedProfile === null}
              endpoint="/api/progress-check/speaking/transcribe/"
            />
            {selectedProfile === null && (
              <p className="text-white/80 text-xs">{t("chooseProfileAboveFirst")}</p>
            )}
            {readyB && (
              <div className="space-y-2">
                <p className="text-sm text-white/80">{t("spokenRecordAgainHint")}</p>
                <button
                  type="button"
                  onClick={onComplete}
                  className="min-h-11 w-full rounded-2xl bg-indigo-700 px-6 text-xs font-black uppercase tracking-widest text-white transition-all hover:bg-indigo-800 active:scale-95"
                >
                  {t("spokenFinishPart")}
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
