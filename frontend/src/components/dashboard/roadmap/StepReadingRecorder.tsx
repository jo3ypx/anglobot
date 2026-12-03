/**
 * src/components/dashboard/roadmap/StepReadingRecorder.tsx
 *
 * Gravar a leitura do texto **fora** da conversa da lição: no card do step, ou
 * seja, depois de o step estar concluído.
 *
 * Faz as mesmas três coisas que o bloco da lição (RecordingBlock): gravar,
 * ouvir a tentativa, e guardar ou repetir. Ouvir as guardadas, analisar a
 * pronúncia e apagar continuam na tabela, que é a mesma dos dois lados
 * (RecordingsModal) — nada disso cresce aqui.
 *
 * **O tecto é o mesmo e continua de onde estava.** As gravações guardadas são
 * contadas por unidade e variante no servidor, não por sessão nem por step:
 * duas guardadas na lição deixam lugar para uma, e a quarta é recusada com
 * `recording_limit_reached`. O contador aqui serve para o aluno ver quantos
 * lugares lhe restam; quem decide é o servidor, porque dois separadores
 * abertos passariam ao lado de um limite só do browser.
 *
 * O texto a ler não vem aqui dentro: quem monta isto põe-no ao lado
 * (StepContentModal usa o ReferenceSplit), para se poder ler e gravar sem
 * andar para cima e para baixo.
 */
import React, { useCallback, useEffect, useState } from "react";
import { Check, Loader2, Mic, Pause, Play, RotateCcw, Square } from "lucide-react";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { useReadingRecording } from "../../../hooks/chat/lesson/useReadingRecording";
import { AlertModal } from "../../common/AlertModal";
import { formatDuration } from "../../../lib/recordingDuration";

/** Leituras que o aluno pode guardar por unidade. O servidor recusa a quarta. */
const MAX_KEPT = 3;

/** Classes comuns aos botões, iguais às do bloco da lição. */
const TOOL_BUTTON =
  "flex min-h-11 items-center gap-2 rounded-xl border px-3 text-xs font-bold uppercase tracking-wider transition-colors disabled:cursor-not-allowed disabled:opacity-60";
/** Cores de um botão em repouso. */
const TOOL_IDLE = "border-white/40 bg-white/5 text-white hover:bg-white/10";

/** Props do `StepReadingRecorder`. */
interface StepReadingRecorderProps {
  /** Código da unidade a que a gravação pertence. */
  unitId: string;
  /** Variante do inglês da conta. */
  variant: string;
  /** Step a que a gravação pertence, para não se misturar com as do Practice. */
  step: string;
  /** Quantas leituras já estão guardadas; decide se ainda há lugar. */
  kept: number;
  /** Chamado depois de uma gravação ser guardada, para recontar. */
  onSaved: () => void;
}

/**
 * Desenha o botão de gravar, ou — com uma tentativa por decidir — os botões de
 * a ouvir, guardar e repetir. Cheio, o botão sai e fica o texto que diz o que
 * é preciso para o trazer de volta.
 */
export const StepReadingRecorder: React.FC<StepReadingRecorderProps> = ({
  unitId,
  variant,
  step,
  kept,
  onSaved,
}) => {
  const { t } = useTranslation();
  const [limitReached, setLimitReached] = useState(false);

  const handleSaved = useCallback(() => {
    setLimitReached(false);
    onSaved();
  }, [onSaved]);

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
    onSaved: handleSaved,
  });

  // Fechar o card a meio: a gravação em curso pára e a tentativa por decidir é
  // deitada fora. Nunca sobe sem o aluno mandar.
  useEffect(
    () => () => {
      stopRecording();
      handleDiscardTake();
    },
    [stopRecording, handleDiscardTake],
  );

  const full = kept >= MAX_KEPT;

  if (!isSupported) {
    return <p className="text-sm font-medium text-white/80">{t("scriptRecordingUnsupported")}</p>;
  }

  if (isReviewing && take) {
    return (
      <div className="space-y-3">
        <div role="group" aria-label={t("scriptRecordingTake")} className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={handleTakePlayback}
            aria-pressed={isPlaying}
            className={`${TOOL_BUTTON} ${
              isPlaying ? "border-emerald-300/70 bg-emerald-800 text-white" : TOOL_IDLE
            }`}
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
          <button
            type="button"
            onClick={handleDiscardTake}
            disabled={isSaving}
            className={`${TOOL_BUTTON} ${TOOL_IDLE}`}
          >
            <RotateCcw size={14} aria-hidden="true" />
            {t("scriptRecordingAgain")}
          </button>
        </div>
        <p className="text-sm font-medium text-white/80">{t("scriptRecordingTakeNotSaved")}</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {/* Cheio: o botão não fica ali a não fazer nada — sai, e o texto diz o
          que é preciso para o trazer de volta (apagar uma na tabela, que está
          ao lado). */}
      {full ? (
        <p className="text-sm font-medium text-amber-200">{t("scriptRecordingFull")}</p>
      ) : (
        <button
          type="button"
          onClick={handleToggleRecording}
          disabled={isSaving}
          className={`${TOOL_BUTTON} ${
            isRecording ? "border-red-200/70 bg-red-800 text-white" : TOOL_IDLE
          }`}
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

      {/* O servidor também recusa, e a recusa dele é a que conta: dois
          separadores abertos passariam ao lado do contador do browser. */}
      {limitReached && !full && (
        <p role="alert" className="text-sm font-medium text-amber-200">
          {t("scriptRecordingFull")}
        </p>
      )}

      <AlertModal
        isOpen={errorKey !== null}
        onClose={() => {
          if (errorKey === "recordingLimitReached") setLimitReached(true);
          clearError();
        }}
        title={t("recordingErrorTitle")}
        body={errorKey ? t(errorKey) : ""}
        labelledBy={`step-recording-error-${unitId}-${step}`}
      />
    </div>
  );
};
