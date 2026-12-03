// src/components/chat/assessment/exam/exercises/speaking/LongTurn.tsx
//
// Speaking do exame, Exercise 2: descrever e comparar fotografias. As duas
// fotografias e as duas perguntas são escolhidas pelo LLM (POST
// /api/exam/speaking/long-turn/) uma única vez por sessão; o backend guarda a
// escolha, por isso um refresh não a muda. Uma falha a obter a escolha é
// repetida uma vez; se voltar a falhar, fica um aviso que não interrompe e o
// botão "Tentar novamente".
//
// As fotografias ficam todas visíveis; a sequência das perguntas, que dizem
// quais comparar, é a do SpokenQuestionSequence.

import { useState, useEffect } from "react";
import { RotateCcw } from "lucide-react";
import { useTranslation } from "../../../../../../hooks/i18n/useTranslation";
import { API_BASE_URL, EXAM_MEDIA_PATH } from "../../../../../../lib/api";
import { useAuthFetch } from "../../../../../../hooks/auth/useAuthFetch";
import { SpokenQuestionSequence } from "../../../shared/ui/SpokenQuestionSequence";
import { dismissNotice, showNotice } from "../../../../../../lib/noticeStore";
import { imageAlt } from "../../../../../../lib/imageAlt";
import type { ExamSpeakingViewProps } from "../../exerciseProps";

/** Id do aviso de falha ao obter as fotografias e as perguntas. */
const LOAD_NOTICE_ID = "exam-long-turn-load";

/**
 * Pede ao servidor as duas fotografias e as duas perguntas da sessão, mostra-as
 * e recolhe a resposta falada. Os caminhos em `content.photos` já incluem a
 * pasta da opção (option_N/), relativos a EXAM_MEDIA_PATH.
 */
export const LongTurn: React.FC<ExamSpeakingViewProps> = ({
  exercise,
  answers,
  onSelect,
  sessionId,
}) => {
  const { t } = useTranslation();
  const content = exercise.content as {
    topic: string;
    photos: string[];
  };
  const authFetch = useAuthFetch();

  const [generated, setGenerated] = useState<{
    selected_photos: string[];
    selected_photo_indexes: number[];
    questions: string[];
  } | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    const request = async () => {
      try {
        const res = await authFetch("/api/exam/speaking/long-turn/", {
          method: "POST",
          json: { session_id: sessionId },
        });
        const data = res.ok ? await res.json() : null;
        return data?.selected_photos && data?.questions ? data : null;
      } catch {
        return null;
      }
    };
    const load = async () => {
      const data = (await request()) ?? (cancelled ? null : await request());
      if (cancelled) return;
      if (data) {
        setGenerated(data);
        setLoadError(false);
        dismissNotice(LOAD_NOTICE_ID);
      } else {
        setLoadError(true);
        showNotice({ id: LOAD_NOTICE_ID, messageKey: "couldNotLoadExercise" });
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId, loadAttempt]);
  useEffect(() => () => dismissNotice(LOAD_NOTICE_ID), []);

  const retryLoad = () => {
    setLoadError(false);
    dismissNotice(LOAD_NOTICE_ID);
    setLoadAttempt((n) => n + 1);
  };

  return (
    <div className="space-y-5">
      {content.topic && (
        <p className="text-indigo-300 text-sm font-black uppercase tracking-widest text-center">
          {content.topic}
        </p>
      )}

      {/* Todas as fotografias ficam visíveis; só as perguntas (que dizem
          quais comparar) aparecem uma de cada vez. As duas escolhidas pelo
          LLM ficam destacadas quando a geração termina. */}
      <div className="grid grid-cols-2 gap-3">
        {(content.photos ?? []).map((filename, i) => {
          const letter = String.fromCharCode(65 + i);
          const isSelected =
            generated?.selected_photo_indexes?.includes(i) ?? false;
          return (
            <div
              key={filename}
              className={`relative rounded-2xl overflow-hidden border bg-black/20 transition-all ${
                isSelected
                  ? "border-indigo-400/60 ring-2 ring-indigo-400/40"
                  : "border-white/10"
              }`}
            >
              <img
                src={`${API_BASE_URL}${EXAM_MEDIA_PATH}/${filename}`}
                alt={imageAlt(
                  exercise.content,
                  filename,
                  t("photoAlt").replace("{label}", letter),
                  t("photoAlt").replace("{label}", letter),
                )}
                // Inteira e com a altura travada: cortada a preencher uma
                // faixa, as fotografias de pessoas ficavam sem as cabeças.
                className="h-auto max-h-72 w-full object-contain"
              />
              <span className="absolute top-2 left-2 w-7 h-7 rounded-full bg-black/70 border border-white/20 text-white text-sm font-black flex items-center justify-center">
                {letter}
              </span>
            </div>
          );
        })}
      </div>

      {!generated && !loadError && (
        <p className="text-white/80 text-sm italic text-center">
          {t("choosingPhotosToCompare")}
        </p>
      )}
      {loadError && (
        <div className="flex justify-center">
          <button
            type="button"
            onClick={retryLoad}
            className="flex min-h-11 items-center gap-2 rounded-xl border border-white/40 bg-white/5 px-4 text-sm font-bold uppercase tracking-wider text-white transition-colors hover:bg-white/10"
          >
            <RotateCcw size={14} aria-hidden="true" />
            {t("retry")}
          </button>
        </div>
      )}

      {generated && (
        <SpokenQuestionSequence
          questions={generated.questions ?? []}
          questionKey={(index) => `${exercise.exercise_number}-${index + 1}`}
          answers={answers}
          onSelect={onSelect}
          sessionId={sessionId}
          // Guião oficial: cerca de três minutos, mais a comparação inicial.
          durationSeconds={240}
          resetKey={exercise.exercise_number}
          transitionEndpoint="/api/exam/speaking/transition/"
        />
      )}
    </div>
  );
};
