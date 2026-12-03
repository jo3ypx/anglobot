// src/components/chat/assessment/exam/exercises/listening/SimpleMatching.tsx
//
// Listening do exame: associar cada item a uma opção de uma lista, com ou
// sem repetição de opções (ALLOW_REPEATS).

import { renderBold } from "../../../utils/markdown";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ExamListeningViewProps } from "../../exerciseProps";

/**
 * Desenha o contexto, o leitor de áudio, a lista dos itens e, em cada um, o
 * selector das opções ainda disponíveis.
 */
export const SimpleMatching: React.FC<ExamListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  const { t } = useTranslation();
  type Item = { number: number; text: string };
  type OptionT = { letter: string; text: string };
  const content = exercise.content as {
    audio_file: string; plays_allowed?: number; context: string;
    items_label: string; options_label: string;
    items: Item[]; options: OptionT[]; allow_repeats?: boolean;
  };

  // Letras já escolhidas noutros items, desactivadas quando o exercício não
  // permite repetir opções (ALLOW_REPEATS: false no .txt, lido por
  // _parse_simple_matching em load_exam_exercises.py).
  const usedLetters = content.allow_repeats
    ? new Set<string>()
    : new Set(
        (content.items ?? [])
          .map((item) => answers[`${exercise.exercise_number}-${item.number}`])
          .filter(Boolean),
      );

  return (
    <div className="space-y-4">
      <p className="text-white/80 text-lg">{renderBold(content.context)}</p>
      <ExamAudioPlayer
        src={content.audio_file}
        playsAllowed={content.plays_allowed ?? 2}
        playsUsed={audioPlaysUsed[content.audio_file] ?? 0}
        onPlayStart={() => onAudioPlay(content.audio_file)}
      />
      <div className="rounded-xl border border-white/10 overflow-hidden">
        <div className="flex items-center justify-between gap-4 px-4 py-2 bg-indigo-500/10 border-b border-white/10">
          <span className="text-indigo-300 font-black text-xs uppercase tracking-widest">
            {content.items_label}
          </span>
          <span className="text-indigo-300 font-black text-xs uppercase tracking-widest">
            {content.options_label}
          </span>
        </div>
        <div className="divide-y divide-white/5">
          {(content.items ?? []).map((item) => {
            const qKey = `${exercise.exercise_number}-${item.number}`;
            const selected = answers[qKey];
            return (
              <div key={item.number} className="flex items-center justify-between gap-4 px-4 py-3">
                <span className="text-white text-lg font-medium">
                  <span className="text-indigo-300 font-black mr-2">{item.number}</span>
                  {item.text}
                </span>
                <div className="flex items-center gap-2">
                  <span
                    className={`font-black text-lg w-5 text-center shrink-0 ${
                      selected ? "text-indigo-300" : "text-white/80"
                    }`}
                  >
                    {selected || "–"}
                  </span>
                  <select
                    value={selected ?? ""}
                    onChange={(e) => onSelect(qKey, e.target.value)}
                    aria-label={t("answerForQuestion").replace("{number}", String(item.number))}
                    className="bg-white/5 border border-white/40 focus:border-indigo-400 rounded-lg px-3 py-1.5 text-lg text-white outline-none transition-colors max-w-[11rem]"
                  >
                    <option value="" className="bg-[#1A1C26]">—</option>
                    {(content.options ?? []).map((opt) => (
                      <option
                        key={opt.letter}
                        value={opt.letter}
                        disabled={usedLetters.has(opt.letter) && selected !== opt.letter}
                        className="bg-[#1A1C26]"
                      >
                        {opt.text}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
