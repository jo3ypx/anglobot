// src/components/chat/assessment/exam/exercises/reading_use_of_english/MultipleChoiceCloze.tsx
//
// Multiple Choice Cloze do exame: texto com lacunas (GappedText) e as opções de
// cada lacuna. As opções escolhem-se num selector dentro da própria lacuna,
// com a frase à volta à vista.

import { GappedText } from "./GappedText";
import { GapSelect } from "../../../shared/ui/GapSelect";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import type { ExamExerciseViewProps } from "../../exerciseProps";

/**
 * Desenha o título (quando existe) e passa o texto ao GappedText, dando-lhe
 * um `renderGap` que põe um GapSelect em cada lacuna com as opções dessa
 * pergunta. Uma lacuna cujo número não esteja em `questions` não desenha
 * campo nenhum.
 */
export const MultipleChoiceCloze: React.FC<ExamExerciseViewProps> = ({ exercise, answers, onSelect }) => {
  const { t } = useTranslation();
  // Só o que o ecrã usa: a resposta certa de cada pergunta não chega ao
  // browser, porque o servidor a apaga antes de enviar o exercício.
  const content = exercise.content as {
    /** Título do texto; quando vazio, não se desenha cabeçalho. */
    title: string;
    /** Texto com os marcadores [[N]] de cada lacuna. */
    text: string;
    /** Opções de cada lacuna, procuradas pelo número da pergunta. */
    questions: Array<{
      /** Número da lacuna, o mesmo que aparece no marcador [[N]]. */
      number: number;
      /** Letra da opção → texto da opção. */
      options: Record<string, string>;
    }>;
  };

  const questionsByNumber = new Map((content.questions ?? []).map((q) => [q.number, q]));

  return (
    <div className="p-5 rounded-2xl bg-black/20 border border-white/10">
      {content.title && (
        <h2 className="text-indigo-300 font-black text-lg text-center mb-5">
          {content.title}
        </h2>
      )}
      <GappedText
        text={content.text}
        answers={answers}
        onSelect={onSelect}
        exercisePrefix={exercise.exercise_number}
        renderGap={(questionNumber, questionKey) => {
          const question = questionsByNumber.get(questionNumber);
          if (!question) return null;
          return (
            <GapSelect
              value={answers[questionKey] ?? ""}
              onChange={(value) => onSelect(questionKey, value)}
              ariaLabel={t("answerForQuestion").replace("{number}", String(questionNumber))}
              placeholder={t("chooseAnswerPlaceholder")}
              options={Object.entries(question.options).map(([key, text]) => ({
                value: key,
                label: `${key}. ${text}`,
              }))}
            />
          );
        }}
      />
    </div>
  );
};
