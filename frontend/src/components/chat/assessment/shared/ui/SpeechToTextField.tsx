/**
 * src/components/chat/assessment/shared/ui/SpeechToTextField.tsx
 *
 * Resposta falada nos exercícios de Speaking do exame e do Progress Check:
 * grava o microfone, envia o áudio para transcrição (por omissão,
 * `/api/exam/speaking/transcribe/`) e mostra o texto transcrito numa caixa
 * só de leitura. Para mudar a resposta, grava-se outra vez.
 *
 * Regras:
 * - cliques repetidos enquanto se pede o microfone ou se transcreve são
 *   ignorados;
 * - sair do exercício ou o tempo acabar a meio da gravação pára-a e envia o
 *   que foi gravado (a resposta chega ao exercício pelo `onChange`); o
 *   microfone é sempre libertado;
 * - uma transcrição que falha por rede ou erro do servidor é repetida uma vez
 *   sem o aluno fazer nada; se voltar a falhar, a gravação fica guardada, o
 *   aviso que não interrompe explica o que se passou e o botão "Tentar
 *   novamente" envia a mesma gravação;
 * - os erros do microfone respondem ao clique com um AlertModal.
 *
 * Um browser sem MediaRecorder não chega aqui: a verificação do microfone
 * antes da avaliação (useMicrophoneCheck) já o recusa.
 *
 * Por baixo do botão vai sempre uma linha a dizer **o que acontece ao áudio**.
 * O microfone liga-se aqui sem o aluno carregar em nada que o anuncie, e o
 * destino da gravação não é o mesmo nos dois sítios onde este campo é usado:
 * numa avaliação serve a nota da pronúncia e é apagada a seguir, no Practice e
 * nas lições fica em "As tuas gravações". `onRecorded` é o que separa os dois
 * — existe em quem guarda a gravação —, por isso o aviso certo sai daí sem
 * cada ecrã ter de o escolher.
 */

import { useState, useRef, useEffect, useCallback } from "react";
import { Mic, Square, Loader2, RotateCcw } from "lucide-react";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";
import { useAuthFetch } from "../../../../../hooks/auth/useAuthFetch";
import { suppressNextFullscreenExit } from "../../../../../hooks/chat/assessment/fullscreenExitSuppression";
import { AlertModal } from "../../../../common/AlertModal";
import { MIC_ERROR_KEYS, startErrorKey } from "../../../../../lib/readingRecorder";
import { dismissNotice, showNotice } from "../../../../../lib/noticeStore";

/** Gravação à espera de transcrição. */
interface PendingAudio {
  /** O áudio gravado, tal como saiu do `MediaRecorder`. */
  audio: Blob;
  /** Extensão do ficheiro a enviar, tirada do tipo MIME da gravação. */
  ext: string;
}

/** Resultado de um pedido de transcrição. */
type TranscribeResult = { ok: true; transcript: string } | { ok: false; retryable: boolean };

/**
 * Desenha o botão de gravar, o estado da gravação ou da transcrição, e a
 * caixa só de leitura com o texto transcrito.
 */
export const SpeechToTextField: React.FC<{
  /** Transcrição actual desta pergunta. */
  value: string;
  /** Guarda a transcrição nova no exercício. */
  onChange: (val: string) => void;
  /** Sessão em curso, enviada com o áudio para a transcrição. */
  sessionId: number | null;
  /** Chave da pergunta a que esta resposta pertence. */
  questionKey: string;
  /** Chamado com a transcrição de cada gravação nova (depois de `onChange`). */
  onTranscriptReady?: (transcript: string) => void;
  /**
   * Chamado com o áudio de cada gravação nova, para quem precisa de o guardar
   * (a parte oral do Practice guarda-o em "As minhas gravações"). Corre quando
   * a gravação pára, antes da transcrição e sem interferir com ela.
   *
   * `seconds` é o tempo entre começar e parar, medido aqui: o servidor só sabe
   * a duração se o browser lha disser, e sem ela a tabela das gravações mostra
   * `0:00` em todas as da parte oral.
   */
  onRecorded?: (audio: Blob, extension: string, seconds: number) => void;
  /**
   * Chamado quando a gravação começa (true) e acaba (false). O long turn do
   * Practice usa-o para o relógio-guia e para medir o tempo falado; o exame
   * não o passa.
   */
  onRecordingChange?: (recording: boolean) => void;
  /** true desactiva a gravação (por exemplo, com o tempo do exercício esgotado). */
  disabled?: boolean;
  /** Endpoint de transcrição; o Progress Check passa o seu. */
  endpoint?: string;
}> = ({
  value,
  onChange,
  sessionId,
  questionKey,
  onTranscriptReady,
  onRecorded,
  onRecordingChange,
  disabled,
  endpoint = "/api/exam/speaking/transcribe/",
}) => {
  const { t } = useTranslation();
  const [isRequestingMic, setIsRequestingMic] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [micErrorKey, setMicErrorKey] = useState<string | null>(null);
  const [hasPendingAudio, setHasPendingAudio] = useState(false);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  /** Instante em que a gravação começou, para medir quanto durou. */
  const startedAtRef = useRef(0);
  const pendingRef = useRef<PendingAudio | null>(null);
  const busyRef = useRef(false);
  const mountedRef = useRef(true);
  const authFetch = useAuthFetch();
  // Valores e callbacks mais recentes, lidos depois de respostas assíncronas;
  // actualizados num efeito depois de cada render.
  const valueRef = useRef(value);
  const onChangeRef = useRef(onChange);
  const onTranscriptReadyRef = useRef(onTranscriptReady);
  const onRecordedRef = useRef(onRecorded);
  const onRecordingChangeRef = useRef(onRecordingChange);
  const disabledRef = useRef(disabled);
  useEffect(() => {
    valueRef.current = value;
    onChangeRef.current = onChange;
    onTranscriptReadyRef.current = onTranscriptReady;
    onRecordedRef.current = onRecorded;
    onRecordingChangeRef.current = onRecordingChange;
    disabledRef.current = disabled;
  });

  // Avisa quem precisa de saber quando a gravação começa e acaba.
  const reportedRecordingRef = useRef(false);
  useEffect(() => {
    if (reportedRecordingRef.current === isRecording) return;
    reportedRecordingRef.current = isRecording;
    onRecordingChangeRef.current?.(isRecording);
  }, [isRecording]);

  const noticeId = `speech-transcription-${questionKey}`;

  const transcribeOnce = useCallback(
    async (pending: PendingAudio): Promise<TranscribeResult> => {
      try {
        const formData = new FormData();
        formData.append("audio", pending.audio, `recording.${pending.ext}`);
        if (sessionId) formData.append("session_id", String(sessionId));
        formData.append("question_key", questionKey);
        const res = await authFetch(endpoint, { method: "POST", body: formData });
        if (!res.ok) return { ok: false, retryable: res.status === 429 || res.status >= 500 };
        const data: { transcript?: unknown } = await res.json();
        return { ok: true, transcript: String(data.transcript ?? "").trim() };
      } catch {
        return { ok: false, retryable: true };
      }
    },
    [sessionId, questionKey, endpoint, authFetch],
  );

  /** Envia a gravação, repetindo uma vez as falhas que podem passar. */
  const transcribe = useCallback(
    async (pending: PendingAudio) => {
      busyRef.current = true;
      if (mountedRef.current) setIsTranscribing(true);
      dismissNotice(noticeId);
      let result = await transcribeOnce(pending);
      if (!result.ok && result.retryable) result = await transcribeOnce(pending);

      if (result.ok) {
        pendingRef.current = null;
        const current = valueRef.current;
        onChangeRef.current(current ? `${current} ${result.transcript}`.trim() : result.transcript);
        onTranscriptReadyRef.current?.(result.transcript);
      } else {
        pendingRef.current = pending;
        if (mountedRef.current) showNotice({ id: noticeId, messageKey: "transcriptionFailedRetry" });
      }
      busyRef.current = false;
      if (mountedRef.current) {
        setIsTranscribing(false);
        setHasPendingAudio(pendingRef.current !== null);
      }
    },
    [transcribeOnce, noticeId],
  );

  const stopRecording = useCallback(() => {
    const recorder = mediaRecorderRef.current;
    if (recorder && recorder.state !== "inactive") recorder.stop();
  }, []);

  const startRecording = useCallback(async () => {
    if (busyRef.current || disabled) return;
    busyRef.current = true;
    setMicErrorKey(null);
    setIsRequestingMic(true);
    // O pedido de permissão do microfone tira a página do fullscreen; o
    // guard da avaliação não conta essa saída como abandono.
    suppressNextFullscreenExit();

    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (err) {
      busyRef.current = false;
      if (mountedRef.current) {
        setIsRequestingMic(false);
        setMicErrorKey(MIC_ERROR_KEYS[startErrorKey(err)]);
      }
      return;
    }
    // Saiu do exercício ou o tempo acabou enquanto se esperava pela permissão.
    if (!mountedRef.current || disabledRef.current) {
      stream.getTracks().forEach((track) => track.stop());
      busyRef.current = false;
      if (mountedRef.current) setIsRequestingMic(false);
      return;
    }

    const mimeType = MediaRecorder.isTypeSupported("audio/webm")
      ? "audio/webm"
      : MediaRecorder.isTypeSupported("audio/mp4")
        ? "audio/mp4"
        : "";
    const chunks: Blob[] = [];
    let recorder: MediaRecorder;
    try {
      recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      recorder.ondataavailable = (e: BlobEvent) => {
        if (e.data.size > 0) chunks.push(e.data);
      };
      recorder.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
        mediaRecorderRef.current = null;
        if (mountedRef.current) setIsRecording(false);
        const audio = new Blob(chunks, { type: mimeType || "audio/webm" });
        if (audio.size === 0) {
          busyRef.current = false;
          return;
        }
        // Aqui, e não dentro de `transcribe`: o "tentar novamente" volta a
        // chamar a transcrição da mesma gravação, e daí sairia outra cópia
        // dela para "As minhas gravações" a cada falha de rede. A gravação
        // acaba uma vez, por isso guarda-se uma vez.
        const seconds = (Date.now() - startedAtRef.current) / 1000;
        const ext = mimeType.includes("mp4") ? "mp4" : "webm";
        onRecordedRef.current?.(audio, ext, seconds);
        void transcribe({ audio, ext });
      };
      recorder.start();
      startedAtRef.current = Date.now();
    } catch (err) {
      stream.getTracks().forEach((track) => track.stop());
      busyRef.current = false;
      setIsRequestingMic(false);
      setMicErrorKey(MIC_ERROR_KEYS[startErrorKey(err)]);
      return;
    }
    pendingRef.current = null;
    streamRef.current = stream;
    mediaRecorderRef.current = recorder;
    setHasPendingAudio(false);
    setIsRequestingMic(false);
    setIsRecording(true);
  }, [disabled, transcribe]);

  const handleToggleRecording = useCallback(() => {
    if (isRecording) stopRecording();
    else void startRecording();
  }, [isRecording, stopRecording, startRecording]);

  const handleRetry = useCallback(() => {
    if (busyRef.current || !pendingRef.current) return;
    void transcribe(pendingRef.current);
  }, [transcribe]);

  // O tempo acabou a meio da gravação: pára e envia o que foi gravado.
  useEffect(() => {
    if (disabled) stopRecording();
  }, [disabled, stopRecording]);

  // Sair do exercício: pára a gravação (a transcrição continua e chega ao
  // exercício pelo onChange), liberta o microfone e retira o aviso.
  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      const recorder = mediaRecorderRef.current;
      if (recorder && recorder.state !== "inactive") recorder.stop();
      else streamRef.current?.getTracks().forEach((track) => track.stop());
      dismissNotice(noticeId);
    };
  }, [noticeId]);

  const busy = isRequestingMic || isTranscribing;

  return (
    <div className="space-y-2">
      <div className="flex items-start gap-3">
        <div className="flex shrink-0 flex-col gap-2">
          <button
            type="button"
            onClick={handleToggleRecording}
            disabled={(busy && !isRecording) || disabled}
            aria-label={isRecording ? t("stopRecordingAria") : t("startRecording")}
            className={`w-11 h-11 rounded-full border flex items-center justify-center transition-all active:scale-95 ${
              disabled
                ? "bg-white/5 border-white/40 text-white/80 cursor-not-allowed"
                : isRecording
                  ? "bg-red-800 border-red-200/70 text-white animate-pulse"
                  : busy
                    ? "bg-white/5 border-white/40 text-white/80 cursor-not-allowed"
                    : "bg-indigo-700 hover:bg-indigo-800 border-indigo-300/60 text-white"
            }`}
          >
            {busy ? (
              <Loader2 size={16} className="animate-spin" aria-hidden="true" />
            ) : isRecording ? (
              <Square size={16} aria-hidden="true" />
            ) : (
              <Mic size={18} aria-hidden="true" />
            )}
          </button>
          {hasPendingAudio && !busy && !isRecording && (
            <button
              type="button"
              onClick={handleRetry}
              aria-label={t("retry")}
              title={t("retry")}
              className="w-11 h-11 rounded-full border border-white/40 bg-white/5 text-white flex items-center justify-center transition-colors hover:bg-white/10"
            >
              <RotateCcw size={16} aria-hidden="true" />
            </button>
          )}
        </div>
        {/* Transcrição só de leitura. */}
        <div
          aria-live="polite"
          className={`flex-1 min-h-[4.5rem] bg-white/5 border border-white/40 rounded-2xl px-4 py-3 text-lg leading-relaxed transition-all ${
            value ? "text-white" : "text-white/80 italic"
          }`}
        >
          {isTranscribing
            ? t("transcribing")
            : value || (disabled ? t("speakingTimeUpPlaceholder") : t("speakingAnswerPlaceholder"))}
        </div>
      </div>

      {/* O que acontece ao áudio, dito antes de haver áudio nenhum. */}
      <p className="text-sm text-white/80">
        {t(onRecorded ? "recordingNoticeKept" : "recordingNoticeAssessment")}
      </p>

      <AlertModal
        isOpen={micErrorKey !== null}
        onClose={() => setMicErrorKey(null)}
        title={t("recordingErrorTitle")}
        body={micErrorKey ? t(micErrorKey) : ""}
        labelledBy={`speech-mic-error-${questionKey}`}
      />
    </div>
  );
};
