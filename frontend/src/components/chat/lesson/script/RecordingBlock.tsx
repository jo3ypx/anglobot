/**
 * src/components/chat/lesson/script/RecordingBlock.tsx
 *
 * A gravação do aluno a ler o texto em voz alta, dentro da conversa de um step
 * com guião (bloco "recording").
 *
 * O bloco faz três coisas e mais nenhuma: **gravar**, **ouvir a tentativa** e
 * **guardar ou repetir**. Ouvir as guardadas, analisar a pronúncia e apagar
 * estão na tabela, que abre num modal pelo botão — nada disso cresce dentro da
 * conversa.
 *
 * Tentativas, sem limite; guardadas, MAX_KEPT. Só ocupa lugar o que ele
 * escolher depois de se ouvir. Com os lugares cheios, o botão de gravar
 * desaparece e o texto diz que é preciso apagar uma na tabela — que está ali ao
 * lado, porque a lição é a única janela para gravar: uma lição do roadmap não
 * se repete.
 *
 * Uma tentativa por decidir não sai do browser: carregar em Continuar ou
 * recarregar a página deita-a fora, e o ecrã di-lo antes.
 *
 * O texto a ler fica ao lado (ReferenceSplit, como nos exercícios com texto de
 * apoio), para não aparecer uma segunda vez na conversa. Gravar é opcional:
 * "Continuar" está sempre activo, porque um aluno sem microfone, ou que recuse
 * a permissão, tem de poder seguir.
 */
import React, { useCallback, useEffect, useState } from "react";
import { Check, Loader2, Mic, Pause, Play, RotateCcw, Square } from "lucide-react";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import { useAuthFetch } from "../../../../hooks/auth/useAuthFetch";
import { useReadingRecording } from "../../../../hooks/chat/lesson/useReadingRecording";
import { ReferenceSplit } from "../../assessment/shared/ui/ReferenceSplit";
import { SheetBlocks } from "../../../common/reference/ReferenceSheetSection";
import { RecordingsModal } from "../../../common/reference/RecordingsModal";
import { AlertModal } from "../../../common/AlertModal";
import { isNoticeError } from "../../../../lib/readingRecorder";
import { dismissNotice, showNotice } from "../../../../lib/noticeStore";
import type { SheetBlock } from "../../../../lib/lessonScript";
import { formatDuration } from "../../../../lib/recordingDuration";

/** Leituras que o aluno pode guardar por unidade. O servidor recusa a quarta. */
const MAX_KEPT = 3;

/** Props do `RecordingBlock`. */
interface RecordingBlockProps {
  /** Código da unidade a que a gravação pertence. */
  unitId: string;
  /** Variante do inglês da conta ("uk" ou "us"). */
  variant: string;
  /** Identificador do bloco no guião; distingue gravações do mesmo step. */
  blockId: string;
  /** O step a que a gravação pertence, para não se misturar com as do Practice. */
  step: string;
  /** O texto que o aluno lê em voz alta (blocos de ficha), quando o guião o traz. */
  reference?: SheetBlock[] | null;
  /** É a vez deste bloco: só então se pode gravar. */
  isCurrent: boolean;
  /** O botão "Continuar" do percurso (null a rever uma lição feita). */
  action: React.ReactNode;
}

/** Classes comuns aos botões do bloco, para ficarem todos com o mesmo aspecto. */
const TOOL_BUTTON =
  "flex min-h-11 items-center gap-2 rounded-xl border px-3 text-xs font-bold uppercase tracking-wider transition-colors disabled:cursor-not-allowed disabled:opacity-60";
/** Cores de um botão em repouso (sem gravação a decorrer). */
const TOOL_IDLE = "border-white/40 bg-white/5 text-white hover:bg-white/10";

/**
 * Desenha o texto a ler, os botões de gravar e de ver as gravações, e o botão
 * de continuar. Gravar só é possível quando é a vez deste bloco e ainda não se
 * chegou ao limite de gravações guardadas da unidade.
 */
export const RecordingBlock: React.FC<RecordingBlockProps> = ({
  unitId,
  variant,
  blockId,
  step,
  reference,
  isCurrent,
  action,
}) => {
  const { t } = useTranslation();
  const authFetch = useAuthFetch();
  const [modalOpen, setModalOpen] = useState(false);
  const [kept, setKept] = useState<number | null>(null);

  // Quantas já estão guardadas, para saber se ainda há lugar. Recontado depois
  // de guardar e depois de apagar na tabela.
  const countKept = useCallback(async () => {
    try {
      const params = new URLSearchParams({
        unit_id: unitId, variant, step, recording_type: "reading",
      });
      const res = await authFetch(`/api/recordings/?${params.toString()}`);
      if (!res.ok) return;
      const data = (await res.json()) as unknown[];
      setKept(Array.isArray(data) ? data.length : 0);
    } catch {
      // Sem resposta, o botão de gravar fica como está: mais vale deixar
      // tentar (o servidor recusa) do que escondê-lo sem razão.
    }
  }, [authFetch, unitId, variant, step]);

  // O setState fica dentro da função assíncrona, fora do corpo do efeito.
  useEffect(() => {
    const run = async () => {
      await countKept();
    };
    void run();
  }, [countKept]);

  const {
    isRequestingMic,
    isRecording,
    isSaving,
    isSupported,
    errorKey,
    clearError,
    handleToggleRecording,
    stopRecording,
    take,
    isReviewing,
    isPlaying,
    handleTakePlayback,
    handleKeepTake,
    handleDiscardTake,
  } = useReadingRecording(unitId, variant, {
    step,
    reviewBeforeSave: true,
    onSaved: () => void countKept(),
  });

  const full = kept !== null && kept >= MAX_KEPT;

  // "Continuar" (ou o fim do step) a meio: a gravação em curso pára, e a
  // tentativa por decidir é deitada fora — nunca sobe sem ele mandar.
  useEffect(() => {
    if (!isCurrent) {
      stopRecording();
      handleDiscardTake();
    }
  }, [isCurrent, stopRecording, handleDiscardTake]);

  // Erros que chegam depois do clique: aviso que não interrompe. Os que
  // respondem a um clique abrem o AlertModal.
  const noticeId = `reading-recording-${unitId}-${blockId}`;
  const noticeErrorKey = errorKey && isNoticeError(errorKey) ? errorKey : null;
  useEffect(() => {
    if (noticeErrorKey) showNotice({ id: noticeId, messageKey: noticeErrorKey, onClose: clearError });
    else dismissNotice(noticeId);
  }, [noticeErrorKey, noticeId, clearError]);
  useEffect(() => () => dismissNotice(noticeId), [noticeId]);

  const controls = (
    <div className="space-y-4">
      <p lang="en" className="text-lg font-semibold leading-relaxed text-white">
        {t("scriptRecordingTask")}
      </p>

      {!isSupported ? (
        <p className="text-sm font-medium text-white/80">{t("scriptRecordingUnsupported")}</p>
      ) : isReviewing && take ? (
        /* Tentativa por decidir: ouvir, guardar ou repetir. */
        <div className="space-y-3">
          <div role="group" aria-label={t("scriptRecordingTake")} className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={handleTakePlayback}
              aria-pressed={isPlaying}
              className={`${TOOL_BUTTON} ${isPlaying ? "border-emerald-300/70 bg-emerald-800 text-white" : TOOL_IDLE}`}
            >
              {isPlaying ? <Pause size={14} aria-hidden="true" /> : <Play size={14} aria-hidden="true" />}
              {formatDuration(take.durationSeconds)}
            </button>
            <button
              type="button"
              onClick={handleKeepTake}
              disabled={isSaving}
              className={`${TOOL_BUTTON} border-emerald-300/70 bg-emerald-800 text-white`}
            >
              {isSaving ? (
                <Loader2 size={14} className="animate-spin" aria-hidden="true" />
              ) : (
                <Check size={14} aria-hidden="true" />
              )}
              {t("scriptRecordingKeep")}
            </button>
            <button type="button" onClick={handleDiscardTake} disabled={isSaving} className={`${TOOL_BUTTON} ${TOOL_IDLE}`}>
              <RotateCcw size={14} aria-hidden="true" />
              {t("scriptRecordingAgain")}
            </button>
          </div>
          <p className="text-sm font-medium text-white/80">{t("scriptRecordingTakeNotSaved")}</p>
        </div>
      ) : (
        <div className="flex flex-wrap gap-2">
          {isCurrent && !full && (
            <button
              type="button"
              onClick={handleToggleRecording}
              disabled={isSaving}
              className={`${TOOL_BUTTON} ${isRecording ? "border-red-200/70 bg-red-800 text-white" : TOOL_IDLE}`}
            >
              {isRequestingMic ? (
                <Loader2 size={14} className="animate-spin" aria-hidden="true" />
              ) : isRecording ? (
                <Square size={14} aria-hidden="true" />
              ) : (
                <Mic size={14} aria-hidden="true" />
              )}
              {isRecording || isRequestingMic ? t("stopRecording") : t("recordYourself")}
            </button>
          )}
          <button type="button" onClick={() => setModalOpen(true)} className={`${TOOL_BUTTON} ${TOOL_IDLE}`}>
            {t("yourRecordings")}
            {kept !== null && ` (${kept}/${MAX_KEPT})`}
          </button>
        </div>
      )}

      {/* Cheio: o botão de gravar não fica lá a não fazer nada — sai, e o
          texto diz o que é preciso para o trazer de volta. */}
      {isCurrent && full && !isReviewing && (
        <p className="text-sm font-medium text-amber-200">{t("scriptRecordingFull")}</p>
      )}
      {isCurrent && !isReviewing && !full && (
        <p className="text-sm font-medium text-white/80">{t("scriptRecordingOptional")}</p>
      )}
      {action && <div className="flex justify-end">{action}</div>}
    </div>
  );

  return (
    <section
      aria-label={t("scriptRecordingTitle")}
      className="rounded-2xl border border-white/15 bg-black/20 p-4 sm:p-6"
    >
      {reference && reference.length ? (
        <ReferenceSplit
          reference={<SheetBlocks blocks={reference} />}
          referenceLabel={t("readingTextView")}
          mainLabel={t("scriptRecordingTitle")}
        >
          {controls}
        </ReferenceSplit>
      ) : (
        controls
      )}

      <RecordingsModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        unitId={unitId}
        variant={variant}
        step={step}
        recordingType="reading"
        onChanged={() => void countKept()}
      />

      <AlertModal
        isOpen={errorKey !== null && noticeErrorKey === null}
        onClose={clearError}
        title={t("recordingErrorTitle")}
        body={errorKey ? t(errorKey) : ""}
        labelledBy="script-recording-error-title"
      />
    </section>
  );
};
