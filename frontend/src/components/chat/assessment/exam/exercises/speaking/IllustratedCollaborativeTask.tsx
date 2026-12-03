// src/components/chat/assessment/exam/exercises/speaking/IllustratedCollaborativeTask.tsx
//
// Speaking do exame B1, Exercise 3: uma situação e uma imagem com as opções (a
// página do livro, sem recortes nem legendas), seguidas da discussão final com
// perguntas fixas (Part 4).
//
// O bot abre a tarefa (/api/exam/speaking/dialogue/ com a transcrição vazia) e
// depois responde a cada fala do candidato pelo mesmo endpoint.

import { useState, useCallback, useMemo } from "react";
import { Loader2, Mic } from "lucide-react";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { API_BASE_URL, EXAM_MEDIA_PATH } from "../../../../../../lib/api";
import { useAuthFetch } from "../../../../../../hooks/auth/useAuthFetch";
import { useDialogueOpening } from "../../../../../../hooks/chat/assessment/useDialogueOpening";
import { renderBold } from "../../../utils/markdown";
import { SpeechToTextField } from "../../../shared/ui/SpeechToTextField";
import { ExerciseTimer } from "../../../shared/ui/ExerciseTimer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { ExerciseTimeUpNotice } from "../../../shared/ui/ExerciseTimeUpNotice";
import { DIALOGUE_MAX_USER_TURNS, type DialogueTurn } from "./speakingTypes";
import { imageAlt } from "../../../../../../lib/imageAlt";
import type { ExamSpeakingViewProps } from "../../exerciseProps";

/**
 * Desenha duas secções: a situação com a imagem das opções, discutida em
 * diálogo com o bot, e a discussão final com as perguntas fixas.
 */
export const IllustratedCollaborativeTask: React.FC<ExamSpeakingViewProps> = ({ exercise, answers, onSelect, sessionId }) => {
  const { t } = useTranslation();
  const content = exercise.content as {
    topic: string;
    situation: string;
    image: string;
    discussion_questions: string[];
  };

  const authFetch = useAuthFetch();

  type Section = { kind: "task" } | { kind: "discussion" };
  const sections: Section[] = [{ kind: "task" }, { kind: "discussion" }];

  const [activeIndex, setActiveIndex] = useState(0);
  // A última secção fechou: fica a frase de fecho do interlocutor e mais nada.
  const [isFinished, setIsFinished] = useState(false);
  const [dialogues, setDialogues] = useState<Record<string, DialogueTurn[]>>(
    {},
  );
  const [isGenerating, setIsGenerating] = useState(false);
  const [lockedSections, setLockedSections] = useState<Record<string, boolean>>(
    {},
  );

  const activeSection = sections[activeIndex];
  const sectionKey = activeSection.kind === "task" ? "task" : "discussion";
  const turns = useMemo(() => dialogues[sectionKey] ?? [], [dialogues, sectionKey]);
  const userTurnCount = turns.filter((t) => t.role === "user").length;
  const isLastSection = activeIndex === sections.length - 1;
  const isSectionLocked = lockedSections[sectionKey] ?? false;

  // Perguntas da discussão final já respondidas. Governa o botão que fecha a
  // parte, pela mesma regra do botão que avança de secção: uma participação
  // basta, e o tempo esgotado dispensa-a.
  const discussionAnswerCount = (content.discussion_questions ?? []).filter(
    (_, idx) =>
      (answers[`${exercise.exercise_number}-discussion-${idx + 1}`] ?? "").trim()
      !== "",
  ).length;

  // O interlocutor abre a tarefa antes de o candidato falar. A discussão final
  // tem perguntas escritas e não precisa de abertura.
  useDialogueOpening({
    sessionId,
    sectionKey,
    cardTitle: content.situation,
    skip: activeSection.kind !== "task" || turns.length > 0,
    onOpening: (text) =>
      setDialogues((prev) => ({
        ...prev,
        [sectionKey]: [...(prev[sectionKey] ?? []), { role: "bot", text }],
      })),
  });

  const handleTaskTranscript = useCallback(
    async (transcript: string) => {
      const qKey = `${exercise.exercise_number}-${sectionKey}-${userTurnCount + 1}`;
      onSelect(qKey, transcript);

      const newTurns: DialogueTurn[] = [
        ...turns,
        { role: "user", text: transcript },
      ];
      setDialogues((prev) => ({ ...prev, [sectionKey]: newTurns }));

      setIsGenerating(true);
      try {
        const res = await authFetch("/api/exam/speaking/dialogue/", {
          method: "POST",
          json: {
            session_id: sessionId,
            card_title: content.situation,
            card_bullets: [],
            transcript,
            history: newTurns.map((t) => ({
              role: t.role === "user" ? "user" : "assistant",
              content: t.text,
            })),
          },
        });
        const data = await res.json();
        if (res.ok && data.reply) {
          setDialogues((prev) => ({
            ...prev,
            [sectionKey]: [
              ...newTurns,
              { role: "bot", text: String(data.reply) },
            ],
          }));
        }
      } catch {
        // Em caso de erro, não há resposta do bot e a discussão continua.
      } finally {
        setIsGenerating(false);
      }
    },
    [turns, sectionKey, userTurnCount, sessionId, authFetch, onSelect, exercise.exercise_number, content],
  );

  return (
    <div className="space-y-5">
      <StickyExerciseBar className="flex items-center justify-end gap-2">
        {/* Guia de tempo das Parts 3 e 4 (6 minutos): 150 s para a tarefa e
            210 s para a discussão. Esgotado, avisa e não bloqueia — o limite
            duro é o relógio do módulo, contado no servidor. */}
        <ExerciseTimer
          durationSeconds={activeSection.kind === "task" ? 150 : 210}
          resetKey={sectionKey}
          onExpire={() =>
            setLockedSections((prev) => ({ ...prev, [sectionKey]: true }))
          }
        />
      </StickyExerciseBar>
      {isSectionLocked && <ExerciseTimeUpNotice guide />}

      {activeSection.kind === "task" ? (
        <div className="space-y-4">
          <p className="text-white/90 text-lg leading-relaxed p-4 rounded-2xl bg-black/20 border border-white/10">
            {content.situation}
          </p>
          <img
            src={`${API_BASE_URL}${EXAM_MEDIA_PATH}/${content.image}`}
            // A imagem é o objecto da tarefa: a descrição escrita nas
            // fixtures (image_alt.json); sem ela, a situação da tarefa.
            alt={imageAlt(exercise.content, content.image, t("taskImageAlt").replace("{situation}", content.situation))}
            className="w-full rounded-2xl border border-white/10"
          />

          {turns.map((turn, i) => (
            <div
              key={i}
              className={`p-4 rounded-2xl border text-lg leading-relaxed ${
                turn.role === "bot"
                  ? "bg-indigo-500/10 border-indigo-400/30 text-white"
                  : "bg-black/20 border-white/10 text-white/90"
              }`}
            >
              <p className="text-xs font-black uppercase tracking-widest mb-1 text-indigo-300">
                {turn.role === "bot" ? "AngloBot" : t("speakerYou")}
              </p>
              {turn.text}
            </div>
          ))}

          {isGenerating && (
            <div className="flex items-center gap-2 px-4 py-3 rounded-2xl bg-indigo-500/10 border border-indigo-400/30 text-indigo-200 text-sm">
              <Loader2 size={14} className="animate-spin" />
              {t("angloBotThinking")}
            </div>
          )}

          {/* Resposta falada presa em baixo desta secção, que também tem a
              imagem: o aluno fala enquanto olha para ela. */}
          {/* O relógio da secção é um guia: esgotado, continua a dar para
              falar. O limite duro é o do módulo. */}
          {userTurnCount < DIALOGUE_MAX_USER_TURNS && !isGenerating && (
              <div className="sticky bottom-0 z-20 -mx-2 rounded-t-2xl px-2 py-2 bg-[rgba(10,14,26,0.92)] backdrop-blur-xl">
                <SpeechToTextField
                  key={`${sectionKey}-${userTurnCount}`}
                  value=""
                  onChange={() => {}}
                  onTranscriptReady={handleTaskTranscript}
                  sessionId={sessionId}
                  questionKey={`${exercise.exercise_number}-${sectionKey}-${userTurnCount + 1}`}
                />
              </div>
            )}
        </div>
      ) : (
        <div className="space-y-4">
          {(content.discussion_questions ?? []).map((question, idx) => {
            const qKey = `${exercise.exercise_number}-discussion-${idx + 1}`;
            return (
              <div
                key={idx}
                className="exercise-block p-5 space-y-3"
              >
                <p className="exercise-body-text">
                  <span className="text-indigo-300 font-black mr-2">
                    {idx + 1}.
                  </span>
                  {renderBold(question)}
                </p>
                <SpeechToTextField
                  value={answers[qKey] ?? ""}
                  onChange={(val) => onSelect(qKey, val)}
                  sessionId={sessionId}
                  questionKey={qKey}
                />
              </div>
            );
          })}
        </div>
      )}

      {/* Na última secção não há para onde avançar, e o que fecha a parte é a
          frase do interlocutor — sem ela o candidato responde à última
          pergunta e fica no ecrã sem sinal de que acabou. A saída é a barra de
          navegação do módulo, que o exercício não controla. */}
      {!isLastSection ? (
        <button
          type="button"
          onClick={() => setActiveIndex((i) => i + 1)}
          disabled={
            activeSection.kind === "task" &&
            userTurnCount === 0 &&
            !isSectionLocked
          }
          className="px-6 py-3 rounded-2xl bg-indigo-700 hover:bg-indigo-800 disabled:opacity-40 disabled:cursor-not-allowed text-white font-black text-xs uppercase tracking-widest transition-all active:scale-95"
        >
          {t("moveToDiscussion")}
        </button>
      ) : isFinished ? (
        <div className="flex items-center gap-2 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm italic text-white/80">
          <Mic size={14} className="shrink-0 text-indigo-300" aria-hidden="true" />
          {t("spokenPartClosing")}
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setIsFinished(true)}
          disabled={discussionAnswerCount === 0 && !isSectionLocked}
          className="px-6 py-3 rounded-2xl bg-indigo-700 hover:bg-indigo-800 disabled:opacity-40 disabled:cursor-not-allowed text-white font-black text-xs uppercase tracking-widest transition-all active:scale-95"
        >
          {t("spokenFinishPart")}
        </button>
      )}
    </div>
  );
};
