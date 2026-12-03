/**
 * src/hooks/chat/useChatSpeechToText.ts
 *
 * Resposta por voz no ChatInput da lição e do free talk: grava o microfone
 * (MediaRecorder) e transcreve no servidor (/api/chat/transcribe/, Whisper).
 * A transcrição não fica associada a nenhuma sessão nem é guardada. O texto
 * é acrescentado à caixa de chat para o aluno rever antes de enviar.
 *
 * Regras:
 * - cliques repetidos enquanto se pede o microfone ou se transcreve são
 *   ignorados;
 * - ao sair do chat a meio da gravação, o gravador pára e o microfone é
 *   libertado;
 * - uma transcrição que falha por rede ou erro do servidor é repetida uma vez
 *   sem o aluno fazer nada;
 * - os erros ficam como chave de tradução (`errorKey`), para o texto
 *   acompanhar a língua activa; o ChatInput mostra-os num AlertModal, porque
 *   o aluno está à espera da transcrição que pediu.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { useAuthFetch } from "../auth/useAuthFetch";
import { MIC_ERROR_KEYS, startErrorKey } from "../../lib/readingRecorder";

/** O estado do microfone e as acções que o ChatInput usa. */
export interface UseChatSpeechToTextReturn {
  /** true enquanto o microfone está a gravar. */
  isRecording: boolean;
  /** true enquanto o áudio está a ser transcrito no servidor. */
  isTranscribing: boolean;
  /** true quando o browser tem `getUserMedia` e `MediaRecorder`; sem isso o botão não aparece. */
  isSupported: boolean;
  /** Chave de tradução do último erro, ou null. */
  errorKey: string | null;
  /** Apaga o erro, chamado ao fechar o aviso. */
  clearError: () => void;
  /** Começa a gravar, ou pára a gravação em curso e manda transcrever. */
  toggleRecording: () => void;
}

/**
 * Grava o microfone e acrescenta a transcrição ao texto da caixa.
 *
 * @param value O texto que está na caixa; a transcrição é acrescentada a ele.
 * @param onChange Escreve o texto da caixa com a transcrição já junta.
 */
export function useChatSpeechToText(
  value: string,
  onChange: (val: string) => void,
): UseChatSpeechToTextReturn {
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [errorKey, setErrorKey] = useState<string | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const busyRef = useRef(false);
  const mountedRef = useRef(true);
  const authFetch = useAuthFetch();

  // Valores e callbacks mais recentes, lidos depois de respostas assíncronas.
  const valueRef = useRef(value);
  const onChangeRef = useRef(onChange);
  useEffect(() => {
    valueRef.current = value;
    onChangeRef.current = onChange;
  });

  const isSupported =
    typeof navigator !== "undefined" &&
    !!navigator.mediaDevices?.getUserMedia &&
    typeof MediaRecorder !== "undefined";

  /** Um pedido de transcrição: o texto, ou null com `retryable` a dizer se vale a pena repetir. */
  const transcribeOnce = async (audio: Blob, ext: string): Promise<{ transcript: string | null; retryable: boolean }> => {
    try {
      const formData = new FormData();
      formData.append("audio", audio, `recording.${ext}`);
      const res = await authFetch("/api/chat/transcribe/", { method: "POST", body: formData });
      if (!res.ok) return { transcript: null, retryable: res.status === 429 || res.status >= 500 };
      const data: { transcript?: unknown } = await res.json();
      return { transcript: String(data.transcript ?? "").trim(), retryable: false };
    } catch {
      return { transcript: null, retryable: true };
    }
  };

  const transcribe = async (audio: Blob, ext: string) => {
    if (mountedRef.current) setIsTranscribing(true);
    let result = await transcribeOnce(audio, ext);
    if (result.transcript === null && result.retryable) result = await transcribeOnce(audio, ext);
    busyRef.current = false;
    if (!mountedRef.current) return;
    setIsTranscribing(false);
    if (result.transcript === null) {
      setErrorKey("transcriptionFailed");
      return;
    }
    if (result.transcript) {
      const current = valueRef.current;
      onChangeRef.current(current ? `${current} ${result.transcript}`.trim() : result.transcript);
    }
  };

  const startRecording = async () => {
    if (busyRef.current || !isSupported) return;
    busyRef.current = true;
    setErrorKey(null);

    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (err) {
      busyRef.current = false;
      if (mountedRef.current) setErrorKey(MIC_ERROR_KEYS[startErrorKey(err)]);
      return;
    }
    if (!mountedRef.current) {
      stream.getTracks().forEach((track) => track.stop());
      busyRef.current = false;
      return;
    }

    const mimeType = MediaRecorder.isTypeSupported("audio/webm")
      ? "audio/webm"
      : MediaRecorder.isTypeSupported("audio/mp4")
        ? "audio/mp4"
        : "";
    const chunks: Blob[] = [];
    try {
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      recorder.ondataavailable = (e: BlobEvent) => {
        if (e.data.size > 0) chunks.push(e.data);
      };
      recorder.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
        mediaRecorderRef.current = null;
        if (mountedRef.current) setIsRecording(false);
        const audio = new Blob(chunks, { type: mimeType || "audio/webm" });
        if (audio.size === 0 || !mountedRef.current) {
          busyRef.current = false;
          return;
        }
        void transcribe(audio, mimeType.includes("mp4") ? "mp4" : "webm");
      };
      recorder.start();
      streamRef.current = stream;
      mediaRecorderRef.current = recorder;
      setIsRecording(true);
    } catch (err) {
      stream.getTracks().forEach((track) => track.stop());
      busyRef.current = false;
      setErrorKey(MIC_ERROR_KEYS[startErrorKey(err)]);
    }
  };

  const toggleRecording = () => {
    const recorder = mediaRecorderRef.current;
    if (recorder && recorder.state !== "inactive") recorder.stop();
    else void startRecording();
  };

  // Sair do chat a meio da gravação: pára o gravador e liberta o microfone.
  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      const recorder = mediaRecorderRef.current;
      if (recorder && recorder.state !== "inactive") recorder.stop();
      else streamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  const clearError = useCallback(() => setErrorKey(null), []);

  return {
    isRecording,
    isTranscribing,
    isSupported,
    errorKey,
    clearError,
    toggleRecording,
  };
}
