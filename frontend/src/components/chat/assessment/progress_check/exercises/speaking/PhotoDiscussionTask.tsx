/**
 * src/components/chat/assessment/progress_check/exercises/speaking/PhotoDiscussionTask.tsx
 *
 * Speaking do Progress Check (exercise_type "photo_discussion_task"): quatro
 * fotografias em grelha, três listas de "useful language" (speculating,
 * evaluating, suggesting) sempre visíveis e duas partes faladas. As
 * respostas ficam em "{exerciseNumber}-A-1" e "{exerciseNumber}-B-1", as
 * chaves que a pontuação do Speaking lê.
 *
 * A transcrição de cada parte fica no ecrã até o aluno confirmar, e o relógio
 * de cada parte é um guia: esgotado, avisa e não bloqueia — o limite duro é o
 * relógio do módulo, contado no servidor.
 */

import React, { useState } from "react";
import { ImageOff } from "lucide-react";
import { API_BASE_URL, PROGRESS_CHECK_MEDIA_PATH } from "../../../../../../lib/api";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { SpeechToTextField } from "../../../shared/ui/SpeechToTextField";
import { ExerciseTimer } from "../../../shared/ui/ExerciseTimer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { ExerciseTimeUpNotice } from "../../../shared/ui/ExerciseTimeUpNotice";
import { imageAlt, type WithImageAlts } from "../../../../../../lib/imageAlt";
import type { ProgressCheckSpokenViewProps } from "../../exerciseProps";

/** O `content` do exercício, como vem do backend. */
export interface PhotoDiscussionTaskContent {
  /** Caminhos das fotografias, relativos a `PROGRESS_CHECK_MEDIA_PATH`, pela ordem da grelha. */
  photos: string[];
  /** Enunciado da Part A. */
  part_a_instructions: string;
  /** Enunciado da Part B. */
  part_b_instructions: string;
  /** As três listas de expressões úteis, sempre à vista durante as duas partes. */
  useful_language: {
    /** Expressões para descrever o que se passa nas fotografias por hipótese. */
    speculating: string[];
    /** Expressões para avaliar as opções. */
    evaluating: string[];
    /** Expressões para propor alternativas. */
    suggesting_alternatives: string[];
  };
}

/** Letra de cada fotografia da grelha, pela ordem em que vêm. */
const PHOTO_LABELS = ["A", "B", "C", "D"];

/** Uma das três listas de expressões úteis: título e frases. */
const UsefulLanguageBox: React.FC<{ title: string; phrases: string[] }> = ({ title, phrases }) => (
  <div className="p-3 rounded-xl bg-white/5 border border-white/10 space-y-1.5">
    <p className="text-indigo-300 text-xs font-black uppercase tracking-widest">{title}</p>
    <ul className="space-y-1">
      {phrases.map((p, i) => (
        <li key={i} className="text-white/80 text-sm leading-relaxed">
          {p}
        </li>
      ))}
    </ul>
  </div>
);

/**
 * Grelha de duas colunas com as fotografias, cada uma com a sua letra no
 * canto. Um caminho vazio dá lugar ao ícone de imagem em falta.
 */
const PhotoGrid: React.FC<{ photos: string[]; alts?: WithImageAlts }> = ({ photos, alts }) => {
  const { t } = useTranslation();
  return (
    <div className="grid grid-cols-2 gap-2">
      {photos.map((photo, i) => {
        const src = photo ? `${API_BASE_URL}${PROGRESS_CHECK_MEDIA_PATH}/${photo}` : "";
        return (
          <div key={i} className="relative">
            <span className="absolute top-1.5 left-1.5 z-10 w-6 h-6 rounded-lg bg-black/60 border border-white/20 flex items-center justify-center text-white text-xs font-black">
              {PHOTO_LABELS[i] ?? i + 1}
            </span>
            {src ? (
              <img
                src={src}
                alt={imageAlt(
                  alts,
                  photo,
                  t("photoAlt").replace("{label}", String(PHOTO_LABELS[i] ?? i + 1)),
                  t("photoAlt").replace("{label}", String(PHOTO_LABELS[i] ?? i + 1)),
                )}
                className="w-full aspect-square object-cover rounded-xl border border-white/10"
              />
            ) : (
              <div className="w-full aspect-square rounded-xl border border-dashed border-white/20 flex items-center justify-center text-white/80">
                <ImageOff size={20} />
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};

/**
 * Mostra a grelha das fotografias e as três listas de expressões úteis, com a
 * resposta falada da Part A e, a seguir, a da Part B.
 */
export const PhotoDiscussionTask: React.FC<ProgressCheckSpokenViewProps<PhotoDiscussionTaskContent>> = ({
  exerciseNumber,
  content,
  sessionId,
  answers,
  onSelect,
  onComplete,
}) => {
  const { t } = useTranslation();
  const [part, setPart] = useState<"A" | "B">("A");
  const [isLocked, setIsLocked] = useState(false);
  // A transcrição de cada parte chegou e espera confirmação: sem este
  // passo a parte mudava antes de o aluno ler o que ficou escrito.
  const [readyA, setReadyA] = useState(false);
  const [readyB, setReadyB] = useState(false);

  const keyA = `${exerciseNumber}-A-1`;
  const keyB = `${exerciseNumber}-B-1`;

  // O aviso é da parte que acabou, e não do exercício: sem o repor, a Part B
  // nascia a dizer que o tempo tinha acabado.
  const advanceA = () => {
    setIsLocked(false);
    setPart("B");
  };

  // Tudo é filho directo da mesma coluna: o temporizador (preso ao topo), as
  // fotografias e o campo de resposta (preso em baixo). Uma barra presa só se
  // move dentro do elemento pai, por isso temporizador e resposta ficam à vista
  // enquanto o aluno olha para as fotografias, nas duas partes.
  return (
    <div className="space-y-5">
      <StickyExerciseBar className="flex items-center justify-end gap-2">
        {part === "A" ? (
          <ExerciseTimer
            key="A"
            durationSeconds={120}
            resetKey={`${exerciseNumber}-A`}
            onExpire={() => setIsLocked(true)}
          />
        ) : (
          <ExerciseTimer
            key="B"
            durationSeconds={180}
            resetKey={`${exerciseNumber}-B`}
            onExpire={() => setIsLocked(true)}
          />
        )}
      </StickyExerciseBar>
      {isLocked && <ExerciseTimeUpNotice guide />}

      <PhotoGrid photos={content.photos ?? []} alts={content as WithImageAlts} />

      {part === "A" ? (
        <>
          <p className="text-white/80 text-sm">{content.part_a_instructions}</p>
          <UsefulLanguageBox title={t("usefulLanguageSpeculating")} phrases={content.useful_language?.speculating ?? []} />
        </>
      ) : (
        <>
          <p className="text-white/80 text-sm">{content.part_b_instructions}</p>
          <div className="grid sm:grid-cols-2 gap-2">
            <UsefulLanguageBox title={t("usefulLanguageEvaluating")} phrases={content.useful_language?.evaluating ?? []} />
            <UsefulLanguageBox title={t("usefulLanguageSuggesting")} phrases={content.useful_language?.suggesting_alternatives ?? []} />
          </div>
        </>
      )}

      <div className="sticky bottom-0 z-20 exercise-block p-5 space-y-3 bg-[rgba(10,14,26,0.92)] backdrop-blur-xl">
        {part === "A" ? (
          <SpeechToTextField
            key="A"
            value={answers[keyA] ?? ""}
            onChange={(val) => onSelect(keyA, val)}
            sessionId={sessionId}
            questionKey={keyA}
            onTranscriptReady={() => setReadyA(true)}
            // Transcrição no endpoint do Progress Check (a sessão é uma
            // ProgressCheckSession).
            endpoint="/api/progress-check/speaking/transcribe/"
          />
        ) : (
          <SpeechToTextField
            key="B"
            value={answers[keyB] ?? ""}
            onChange={(val) => onSelect(keyB, val)}
            sessionId={sessionId}
            questionKey={keyB}
            onTranscriptReady={() => setReadyB(true)}
            endpoint="/api/progress-check/speaking/transcribe/"
          />
        )}
        {(part === "A" ? readyA : readyB) && (
          <div className="space-y-2">
            <p className="text-sm text-white/80">{t("spokenRecordAgainHint")}</p>
            <button
              type="button"
              onClick={part === "A" ? advanceA : onComplete}
              className="min-h-11 w-full rounded-2xl bg-indigo-700 px-6 text-xs font-black uppercase tracking-widest text-white transition-all hover:bg-indigo-800 active:scale-95"
            >
              {t("spokenFinishPart")}
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
