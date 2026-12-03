// src/components/chat/assessment/exam/exercises/listening/MultipleSelect.tsx
//
// Listening do exame em que cada pergunta tem várias respostas certas
// (select_count). A resposta é guardada como letras separadas por vírgulas
// ("A,C,D"), na mesma estrutura de respostas (Record<string, string>) do
// resto do exame. Formato lido por _parse_multiple_select
// (load_exam_exercises.py).

import { renderBold } from "../../../utils/markdown";
import { ExamAudioPlayer } from "../../../shared/ui/ExamAudioPlayer";
import { StickyExerciseBar } from "../../../shared/ui/StickyExerciseBar";
import { OptionButton } from "../../../shared/ui/OptionButton";
import type { ExamListeningViewProps } from "../../exerciseProps";

/**
 * Desenha o leitor de áudio e, por pergunta, as opções que se marcam e
 * desmarcam até ao número de respostas pedido.
 */
export const MultipleSelect: React.FC<ExamListeningViewProps> = ({ exercise, answers, onSelect, audioPlaysUsed, onAudioPlay }) => {
  type Question = { number: number; stem: string };
  const content = exercise.content as {
    audio_file: string;
    plays_allowed?: number;
    options: Record<string, string>;
    select_count: number;
    questions: Question[];
  };
  const options = content.options ?? {};
  const selectCount = content.select_count ?? 1;

  const toggleOption = (qKey: string, optionKey: string) => {
    const current = (answers[qKey] ?? "").split(",").filter(Boolean);
    const isSelected = current.includes(optionKey);
    let next: string[];
    if (isSelected) {
      next = current.filter((k) => k !== optionKey);
    } else if (current.length < selectCount) {
      next = [...current, optionKey];
    } else {
      // Já atingiu o limite — não faz nada silenciosamente, mantém a
      // selecção actual (não substitui a mais antiga sem o aluno a
      // desmarcar primeiro, para evitar troca acidental).
      next = current;
    }
    onSelect(qKey, next.join(","));
  };

  return (
    <div className="space-y-4">
      <StickyExerciseBar>
        <ExamAudioPlayer
          src={content.audio_file}
          playsAllowed={content.plays_allowed ?? 2}
          playsUsed={audioPlaysUsed[content.audio_file] ?? 0}
          onPlayStart={() => onAudioPlay(content.audio_file)}
        />
      </StickyExerciseBar>
      {(content.questions ?? []).map((q) => {
        const qKey = `${exercise.exercise_number}-${q.number}`;
        const selected = (answers[qKey] ?? "").split(",").filter(Boolean);
        return (
          <div
            key={q.number}
            className="exercise-block p-4 space-y-2"
          >
            <div className="flex items-center justify-between">
              <p className="exercise-body-text">
                <span className="text-indigo-300 font-black mr-1">{q.number}.</span>
                {renderBold(q.stem)}
              </p>
              <span className="exercise-small-badge">
                {selected.length}/{selectCount}
              </span>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-1.5 pl-2">
              {Object.entries(options).map(([key, text]) => (
                <OptionButton
                  key={key}
                  questionKey={qKey}
                  optionKey={key}
                  optionText={text}
                  selected={selected.includes(key)}
                  onSelect={() => toggleOption(qKey, key)}
                />
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
};
