// src/components/chat/assessment/exam/exercises/listening/MultipleMatching.tsx
//
// Listening do exame com correspondência: para cada tarefa, cada orador escolhe
// uma das opções.

import { renderBold } from "../../../utils/markdown";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ExamListeningViewProps } from "../../exerciseProps";

/**
 * Desenha o leitor de áudio e, por tarefa, a lista de oradores, cada um com
 * um selector das opções dessa tarefa.
 */
export const MultipleMatching: React.FC<ExamListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  const { t } = useTranslation();
  type Task = {
    task: number;
    prompt: string;
    question: string;
    options: Array<{ key: string; text: string }>;
    speakers: Record<string, { question_number: number }>;
  };
  const content = exercise.content as {
    audio_file: string;
    plays_allowed?: number;
    tasks: Task[];
  };

  return (
    <div className="space-y-6">
      <StickyExerciseBar>
        <ExamAudioPlayer
          src={content.audio_file}
          playsAllowed={content.plays_allowed ?? 2}
          playsUsed={audioPlaysUsed[content.audio_file] ?? 0}
          onPlayStart={() => onAudioPlay(content.audio_file)}
        />
      </StickyExerciseBar>
      {(content.tasks ?? []).map((task) => (
        <div
          key={task.task}
          className="exercise-block p-4 space-y-4"
        >
          <p className="indigo-eyebrow-label">
            {t("taskLabel").replace("{number}", String(task.task))}
          </p>
          {task.prompt && (
            <p className="text-white/80 text-lg leading-relaxed italic">
              {renderBold(task.prompt)}
            </p>
          )}
          {task.question && (
            <p className="text-white/90 text-lg leading-relaxed">
              {renderBold(task.question)}
            </p>
          )}
          <div className="grid grid-cols-1 gap-2">
            {(task.options ?? []).map((opt) => (
              <div
                key={opt.key}
                className="px-4 py-2.5 rounded-xl bg-black/20 border border-white/10 text-lg text-white/90 flex items-center gap-2"
              >
                <span className="font-black text-indigo-300 shrink-0">
                  {opt.key}.
                </span>
                <span>{opt.text}</span>
              </div>
            ))}
          </div>
          <div className="space-y-3">
            {Object.entries(task.speakers ?? {}).map(
              ([speaker, { question_number }]) => {
                // Chave "{exercise_number}-{pergunta}".
                const qKey = `${exercise.exercise_number}-${question_number}`;
                return (
                  <div key={speaker} className="space-y-2">
                    {/* pl-9 (36 px) alinha "Speaker N" com o botão "A" da
                        fila de baixo: pl-2 + badge w-6 + mr-1. */}
                    <p className="text-white/80 text-xs font-black uppercase tracking-widest pl-9">
                      {t("speakerLabel").replace("{number}", String(speaker))}
                    </p>
                    <div className="flex flex-wrap items-center gap-2 pl-2">
                      {/* Número da pergunta à esquerda dos botões das opções. */}
                      <span className="mr-1 w-6 h-6 rounded-full bg-indigo-500/20 border border-indigo-400/40 text-indigo-200 text-xs font-black flex items-center justify-center shrink-0">
                        {question_number}
                      </span>
                      {(task.options ?? []).map((opt) => (
                        <button
                          key={opt.key}
                          onClick={() => onSelect(qKey, opt.key)}
                          className={`min-h-11 min-w-11 px-4 py-2 rounded-xl border text-xs font-black uppercase transition-all active:scale-95 ${
                            answers[qKey] === opt.key
                              ? "bg-indigo-500/30 border-indigo-400/60 text-white"
                              : "bg-white/5 border-white/40 text-white/80 hover:text-white hover:border-white/40"
                          }`}
                        >
                          {opt.key}
                        </button>
                      ))}
                    </div>
                  </div>
                );
              },
            )}
          </div>
        </div>
      ))}
    </div>
  );
};
