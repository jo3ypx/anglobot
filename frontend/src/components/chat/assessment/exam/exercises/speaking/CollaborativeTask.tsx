// src/components/chat/assessment/exam/exercises/speaking/CollaborativeTask.tsx
//
// Speaking do exame, Exercise 3: um cartão de discussão com diálogo dinâmico,
// seguido da discussão final com perguntas fixas.
//
// O bot abre o cartão (/api/exam/speaking/dialogue/ com a transcrição vazia) e
// depois responde a cada fala do candidato com um comentário e uma pergunta de
// seguimento, pelo mesmo endpoint.

import { useState, useCallback, useMemo } from "react";
import { Loader2, Mic } from "lucide-react";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { useAuthFetch } from "../../../../../../hooks/auth/useAuthFetch";
import { useDialogueOpening } from "../../../../../../hooks/chat/assessment/useDialogueOpening";
import { renderBold } from "../../../utils/markdown";
import { SpeechToTextField } from "../../../shared/ui/SpeechToTextField";
import { ExerciseTimer } from "../../../shared/ui/ExerciseTimer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { ExerciseTimeUpNotice } from "../../../shared/ui/ExerciseTimeUpNotice";
import { SpidergramCard } from "../../../shared/ui/SpidergramCard";
import { DIALOGUE_MAX_USER_TURNS, type DialogueTurn } from "./speakingTypes";
import type { ExamSpeakingViewProps } from "../../exerciseProps";

/**
 * Desenha uma secção de cada vez: primeiro cada cartão de discussão, com o
 * diálogo que vai sendo gerado a cada resposta, e por fim a discussão final,
 * com as perguntas fixas uma a uma.
 */
export const CollaborativeTask: React.FC<ExamSpeakingViewProps> = ({ exercise, answers, onSelect, sessionId }) => {
  const { t } = useTranslation();
  const content = exercise.content as {
    topic: string;
    prompt_cards: Array<{
      key: string;
      title: string;
      bullets: string[];
      followup_questions: string[];
    }>;
    discussion_questions: string[];
  };

  const authFetch = useAuthFetch();

  type Section =
    | { kind: "card"; card: (typeof content.prompt_cards)[number] }
    | { kind: "discussion" };

  // No exame real cada candidato recebe só um dos dois cartões (1a ou 1b). Com
  // um só candidato, escolhe-se um ao acaso, uma vez, na montagem do componente;
  // o inicializador do useState mantém a escolha nos renders seguintes.
  const [selectedCard] = useState(() => {
    const cards = content.prompt_cards ?? [];
    if (cards.length === 0) return null;
    return cards[Math.floor(Math.random() * cards.length)];
  });

  const sections: Section[] = [
    ...(selectedCard ? [{ kind: "card" as const, card: selectedCard }] : []),
    { kind: "discussion" as const },
  ];

  const [activeIndex, setActiveIndex] = useState(0);
  // A última secção fechou: fica a frase de fecho do interlocutor e mais nada.
  const [isFinished, setIsFinished] = useState(false);
  const [dialogues, setDialogues] = useState<Record<string, DialogueTurn[]>>(
    {},
  );
  const [isGenerating, setIsGenerating] = useState(false);
  // Secções bloqueadas por tempo esgotado: cada secção (cartão, discussão)
  // bloqueia quando o seu ExerciseTimer chega a 0.
  const [lockedSections, setLockedSections] = useState<Record<string, boolean>>(
    {},
  );

  const activeSection = sections[activeIndex];
  const sectionKey =
    activeSection.kind === "card"
      ? `card-${activeSection.card.key}`
      : "discussion";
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

  // O interlocutor abre o cartão antes de o candidato falar. A discussão final
  // tem perguntas escritas e não precisa de abertura.
  useDialogueOpening({
    sessionId,
    sectionKey,
    cardTitle: activeSection.kind === "card" ? activeSection.card.title : "",
    cardBullets: activeSection.kind === "card" ? activeSection.card.bullets : [],
    skip: activeSection.kind !== "card" || turns.length > 0,
    onOpening: (text) =>
      setDialogues((prev) => ({
        ...prev,
        [sectionKey]: [...(prev[sectionKey] ?? []), { role: "bot", text }],
      })),
  });

  const handleCardTranscript = useCallback(
    async (transcript: string) => {
      if (activeSection.kind !== "card") return;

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
            card_title: activeSection.card.title,
            card_bullets: activeSection.card.bullets,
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
        // Em caso de erro, a resposta do candidato já está guardada (onSelect);
        // só falta a reacção do bot, e o exame continua.
      } finally {
        setIsGenerating(false);
      }
    },
    [
      activeSection,
      turns,
      sectionKey,
      userTurnCount,
      sessionId,
      authFetch,
      onSelect,
      exercise.exercise_number,
    ],
  );

  return (
    <div className="space-y-5">
      <StickyExerciseBar className="flex items-center justify-end gap-2">
        {/* Guia de tempo do guião oficial: cerca de dois minutos por cartão e
            até quatro para a discussão final. resetKey muda com a secção, o que
            reinicia a contagem. Esgotado, avisa e não bloqueia — o limite duro
            é o relógio do módulo, contado no servidor. */}
        <ExerciseTimer
          durationSeconds={activeSection.kind === "card" ? 120 : 240}
          resetKey={sectionKey}
          onExpire={() =>
            setLockedSections((prev) => ({ ...prev, [sectionKey]: true }))
          }
        />
      </StickyExerciseBar>
      {isSectionLocked && <ExerciseTimeUpNotice guide />}

      {activeSection.kind === "card" ? (
        <div className="space-y-4">
          <div className="p-5 rounded-2xl bg-black/20 border border-white/10">
            {activeSection.card.bullets?.length > 0 ? (
              <SpidergramCard
                title={activeSection.card.title}
                bullets={activeSection.card.bullets}
              />
            ) : (
              <p className="text-white font-bold text-lg leading-relaxed">
                {renderBold(activeSection.card.title)}
              </p>
            )}
          </div>

          {/* Histórico do diálogo desta secção — candidato e bot alternados */}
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

          {/* O relógio da secção é um guia: esgotado, continua a dar para
              falar. O limite duro é o do módulo. */}
          {userTurnCount < DIALOGUE_MAX_USER_TURNS && !isGenerating && (
              <SpeechToTextField
                key={`${sectionKey}-${userTurnCount}`}
                value=""
                onChange={() => {}}
                onTranscriptReady={handleCardTranscript}
                sessionId={sessionId}
                questionKey={`${exercise.exercise_number}-${sectionKey}-${userTurnCount + 1}`}
              />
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

      {/* Navegação entre secções: o cartão sorteado e, a seguir, a discussão
          final. Na última não há para onde avançar, e o que fecha a parte é a
          frase do interlocutor — sem ela o candidato responde à última
          pergunta e fica no ecrã sem sinal de que acabou. A saída é a barra de
          navegação do módulo, que o exercício não controla. */}
      {!isLastSection ? (
        <button
          type="button"
          onClick={() => setActiveIndex((i) => i + 1)}
          disabled={
            activeSection.kind === "card" &&
            userTurnCount === 0 &&
            !isSectionLocked
          }
          className="px-6 py-3 rounded-2xl bg-indigo-700 hover:bg-indigo-800 disabled:opacity-40 disabled:cursor-not-allowed text-white font-black text-xs uppercase tracking-widest transition-all active:scale-95"
        >
          {sections[activeIndex + 1].kind === "discussion"
            ? t("moveToDiscussion")
            : t("nextCard")}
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
