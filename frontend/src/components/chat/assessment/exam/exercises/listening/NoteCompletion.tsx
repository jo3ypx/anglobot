// src/components/chat/assessment/exam/exercises/listening/NoteCompletion.tsx
//
// Listening do exame com notas para completar: cada nota tem segmentos de texto
// dado e lacunas numeradas com campo de texto.

import { renderBold } from "../../../utils/markdown";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ExamListeningViewProps } from "../../exerciseProps";

/**
 * Desenha o contexto, o leitor de áudio e as notas, alternando os segmentos
 * de texto dado com os campos das lacunas numeradas.
 */
export const NoteCompletion: React.FC<ExamListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  const { t } = useTranslation();
  type Segment = { type: "given" | "gap"; text?: string; number?: number };
  type Note = { label: string; segments: Segment[] };
  const content = exercise.content as {
    audio_file: string; plays_allowed?: number; context: string;
    title: string; notes: Note[];
  };

  return (
    <div className="space-y-4">
      <p className="text-white/80 text-lg">{renderBold(content.context)}</p>
      <StickyExerciseBar>
        <ExamAudioPlayer
          src={content.audio_file}
          playsAllowed={content.plays_allowed ?? 2}
          playsUsed={audioPlaysUsed[content.audio_file] ?? 0}
          onPlayStart={() => onAudioPlay(content.audio_file)}
        />
      </StickyExerciseBar>
      <div className="rounded-xl border border-white/10 overflow-hidden">
        <div className="bg-indigo-500/10 border-b border-white/10 px-4 py-2.5">
          <p className="text-indigo-300 font-black text-sm uppercase tracking-widest text-center">
            {content.title}
          </p>
        </div>
        <div className="divide-y divide-white/5">
          {(content.notes ?? []).map((note, i) => (
            <div key={i} className="flex items-center justify-between gap-4 px-4 py-3">
              <span className="text-white/80 text-sm shrink-0">{note.label}:</span>
              <div className="flex items-center gap-1 flex-wrap justify-end">
                {note.segments.map((seg, j) =>
                  seg.type === "given" ? (
                    <span
                      key={j}
                      className="text-indigo-200 bg-indigo-500/15 px-2 py-0.5 rounded-md text-sm font-semibold"
                    >
                      {seg.text}
                    </span>
                  ) : (
                    <input
                      key={j}
                      type="text"
                      aria-label={t("answerForQuestion").replace("{number}", String(seg.number))}
                      value={answers[`${exercise.exercise_number}-${seg.number}`] ?? ""}
                      onChange={(e) =>
                        onSelect(`${exercise.exercise_number}-${seg.number}`, e.target.value)
                      }
                      placeholder={String(seg.number)}
                      className="w-24 bg-white/5 border border-white/40 focus:border-indigo-400 rounded-md px-2 py-1 text-sm text-white placeholder-white/30 text-center outline-none transition-colors"
                    />
                  ),
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
