/**
 * src/hooks/chat/lesson/useReadingRecording.ts
 *
 * Gravação do aluno a ler o texto do Reading, para ouvir depois (sem
 * avaliação). Liga o controlador lib/readingRecorder.ts, que tem as regras,
 * ao React e ao browser: MediaRecorder para gravar, /api/recordings/save/
 * para guardar (o servidor encripta o áudio), /api/recordings/delete/ para
 * apagar e /api/recordings/ para saber se já há uma gravação da unidade.
 *
 * A reprodução nunca usa um <audio src> apontado ao endpoint: GET
 * /api/recordings/reading/<id>/play/ exige autenticação e devolve os bytes
 * desencriptados, por isso faz-se um pedido autenticado e toca-se um Object
 * URL do blob, libertado quando o leitor é descartado.
 *
 * O controlador é criado num efeito (e descartado na limpeza) para o
 * StrictMode, que monta os efeitos duas vezes, não ficar com uma instância já
 * descartada. Ao desmontar, uma gravação em curso é descartada e o microfone
 * libertado.
 */
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { useAuthFetch } from "../../auth/useAuthFetch";
import { apiErrorKey, readApiError } from "../../../lib/apiErrors";
import { claimAudio, releaseAudio } from "../../../lib/audioBus";
import {
  ReadingRecorder,
  type PlayerLike,
  type ReadingRecorderState,
  type RecorderLike,
} from "../../../lib/readingRecorder";

/** Afinações do hook para o painel que o usa. */
interface UseReadingRecordingOptions {
  /** Chamado antes de começar a gravar (por exemplo, para calar o TTS). */
  onBeforeRecord?: () => void;
  /**
   * Step da lição que está a gravar ("reading"). Fica guardado na gravação e é
   * o que a mantém fora de qualquer lista do Practice.
   */
  step?: string;
  /**
   * Parar de gravar deixa a tentativa por decidir, para o aluno se ouvir antes
   * de a guardar. O painel do fluxo antigo não passa isto e continua a enviar
   * logo, como sempre fez.
   */
  reviewBeforeSave?: boolean;
  /** Chamado depois de uma tentativa ser guardada (para recarregar a tabela). */
  onSaved?: () => void;
}

/** O estado da gravação e os comandos dos botões do painel do Reading. */
export interface UseReadingRecordingReturn {
  /** true quando há uma gravação guardada no servidor para esta unidade. */
  hasRecording: boolean;
  /** Duração da gravação guardada, em segundos; 0 sem gravação. */
  recordingDuration: number;
  /** Data da gravação guardada (ISO), para a mostrar ao lado da duração; null sem gravação. */
  recordingCreatedAt: string | null;
  /**
   * A leitura foi percebida? true / false / null ("não sei", que é também o
   * que se recebe quando o Whisper não correu). **Nunca uma nota** — os
   * limiares não estão calibrados e a heurística não distingue sotaque de
   * erro (services/ai/engines/pronunciation.py).
   */
  recordingIsClear: boolean | null;
  /** true enquanto se espera a autorização do microfone. */
  isRequestingMic: boolean;
  /** true enquanto o microfone está a gravar. */
  isRecording: boolean;
  /** true enquanto a gravação está a ser enviada. */
  isSaving: boolean;
  /** true enquanto a gravação está a ser apagada. */
  isDeleting: boolean;
  /** true enquanto uma gravação está a tocar. */
  isPlaying: boolean;
  /** true enquanto se buscam os bytes do áudio antes de o tocar. */
  isLoadingPlayback: boolean;
  /** true quando o browser tem `getUserMedia` e `MediaRecorder`; sem isso não se grava. */
  isSupported: boolean;
  /** Chave de tradução do último erro, ou null. */
  errorKey: string | null;
  /** Há uma gravação que não ficou guardada e pode ser enviada outra vez. */
  hasUnsavedRecording: boolean;
  /** Apaga o erro, chamado ao fechar o aviso. */
  clearError: () => void;
  /** Envia outra vez a gravação que não ficou guardada. */
  handleRetrySave: () => void;
  /** Começa a gravar, ou pára a gravação em curso. */
  handleToggleRecording: () => void;
  /** Toca a gravação guardada, ou pára-a se já estiver a tocar. */
  handlePlayback: () => void;
  /** Apaga a gravação guardada no servidor. */
  handleDelete: () => void;
  /** Pára a gravação em curso e guarda-a; sem gravação em curso não faz nada. */
  stopRecording: () => void;
  /** Tentativa por decidir: duração, ouvir, guardar, repetir. */
  take: { durationSeconds: number } | null;
  /** true enquanto há uma tentativa por decidir, à espera de ser guardada ou repetida. */
  isReviewing: boolean;
  /** Toca a tentativa por decidir, ou pára-a se já estiver a tocar. */
  handleTakePlayback: () => void;
  /** Guarda a tentativa por decidir e avisa o `onSaved`. */
  handleKeepTake: () => void;
  /** Deita fora a tentativa por decidir, para o aluno repetir a leitura. */
  handleDiscardTake: () => void;
}

/** O estado devolvido enquanto não há controlador, antes de o efeito o criar. */
const IDLE_STATE: ReadingRecorderState = {
  phase: "idle",
  recordingId: null,
  duration: 0,
  isPlaying: false,
  isLoadingPlayback: false,
  errorKey: null,
  hasUnsavedRecording: false,
  take: null,
};

/** Estados HTTP de um envio que pode passar noutra tentativa: conflito, limite de pedidos, erro do servidor. */
function isRetryableStatus(status: number): boolean {
  return status === 409 || status === 429 || status >= 500;
}

/** Subscrição sem efeito, usada enquanto não há controlador a que ouvir. */
const noopSubscribe = () => () => undefined;
/** Leitura do estado enquanto não há controlador; devolve sempre a mesma referência. */
const idleSnapshot = () => IDLE_STATE;

/** Tipo de áudio suportado pelo MediaRecorder: webm (Chrome, Firefox), mp4 (Safari) ou o do browser. */
function preferredMimeType(): string {
  if (MediaRecorder.isTypeSupported("audio/webm")) return "audio/webm";
  if (MediaRecorder.isTypeSupported("audio/mp4")) return "audio/mp4";
  return "";
}

/**
 * Cria o controlador da gravação para uma unidade e expõe o seu estado ao
 * React, com os pedidos ao servidor já ligados.
 *
 * @param unitId Unidade a que a gravação pertence; sem ela não se cria controlador.
 * @param variant A variante de inglês da lição, enviada com a gravação.
 * @param options Afinações do painel que usa o hook.
 */
export function useReadingRecording(
  unitId: string,
  variant: string,
  options: UseReadingRecordingOptions = {},
): UseReadingRecordingReturn {
  const authFetch = useAuthFetch();
  const onBeforeRecordRef = useRef(options.onBeforeRecord);
  useEffect(() => {
    onBeforeRecordRef.current = options.onBeforeRecord;
  });

  const isSupported =
    typeof navigator !== "undefined" &&
    !!navigator.mediaDevices?.getUserMedia &&
    typeof MediaRecorder !== "undefined";

  const [recorder, setRecorder] = useState<ReadingRecorder | null>(null);
  // A data não é assunto do controlador (que só sabe gravar e reproduzir):
  // vem do servidor, tanto ao carregar a gravação que já existe como ao
  // guardar uma nova, e volta a null quando a gravação é apagada.
  const [createdAt, setCreatedAt] = useState<string | null>(null);
  // Veredicto de inteligibilidade do servidor, guardado com a gravação.
  const [isClear, setIsClear] = useState<boolean | null>(null);
  const step = options.step ?? "reading";
  const reviewBeforeSave = options.reviewBeforeSave ?? false;

  useEffect(() => {
    if (!unitId) return;
    const controller = new ReadingRecorder({
      getUserMedia: () => navigator.mediaDevices.getUserMedia({ audio: true }),
      createRecorder: (stream) => {
        const mimeType = preferredMimeType();
        const media = mimeType
          ? new MediaRecorder(stream as MediaStream, { mimeType })
          : new MediaRecorder(stream as MediaStream);
        return media as unknown as RecorderLike;
      },
      now: () => Date.now(),
      upload: async (audio, mimeType, durationSeconds) => {
        const formData = new FormData();
        formData.append("audio", audio, `reading.${mimeType.includes("mp4") ? "mp4" : "webm"}`);
        formData.append("unit_id", unitId);
        formData.append("variant", variant);
        formData.append("recording_type", "reading");
        formData.append("step", step);
        // Com revisão, o aluno escolhe o que guarda: a leitura acrescenta às
        // guardadas em vez de substituir a da unidade. Sem ela, o servidor
        // substitui a gravação anterior dessa unidade.
        if (reviewBeforeSave) formData.append("keep", "true");
        formData.append("duration", String(durationSeconds));
        const res = await authFetch("/api/recordings/save/", { method: "POST", body: formData });
        if (!res.ok) {
          const body = await readApiError(res);
          return {
            ok: false,
            errorKey: apiErrorKey(body.code, "recordingSaveFailed"),
            retryable: isRetryableStatus(res.status),
          };
        }
        const data: { id?: number; duration?: number; created_at?: string; clear?: boolean | null } =
          await res.json();
        if (typeof data.id !== "number") return { ok: false, errorKey: "recordingSaveFailed", retryable: true };
        setCreatedAt(data.created_at ?? new Date().toISOString());
        setIsClear(data.clear ?? null);
        return { ok: true, id: data.id, duration: data.duration ?? durationSeconds };
      },
      remove: async (recordingId) => {
        const res = await authFetch("/api/recordings/delete/", {
          method: "POST",
          json: { recording_id: recordingId },
        });
        return res.ok;
      },
      fetchAudio: async (recordingId) => {
        const res = await authFetch(`/api/recordings/reading/${recordingId}/play/`);
        return res.ok ? res.blob() : null;
      },
      createPlayer: (audio) => {
        const url = URL.createObjectURL(audio);
        const element = new Audio(url);
        // Ouvir a gravação pára o resto do áudio da app, e sair da lição ou
        // começar outro áudio pára a gravação (lib/audioBus.ts).
        const stop = () => element.pause();
        const player: PlayerLike = {
          onended: null,
          onerror: null,
          play: () => {
            claimAudio(stop);
            return element.play();
          },
          pause: () => {
            releaseAudio(stop);
            element.pause();
          },
          dispose: () => {
            releaseAudio(stop);
            element.removeAttribute("src");
            URL.revokeObjectURL(url);
          },
        };
        element.onended = () => {
          releaseAudio(stop);
          player.onended?.();
        };
        element.onerror = () => {
          releaseAudio(stop);
          player.onerror?.();
        };
        return player;
      },
      onBeforeRecord: () => onBeforeRecordRef.current?.(),
      reviewBeforeSave,
    });
    setRecorder(controller);

    let cancelled = false;
    const loadExisting = async () => {
      try {
        const res = await authFetch(
          `/api/recordings/?unit_id=${encodeURIComponent(unitId)}&variant=${encodeURIComponent(variant)}`,
        );
        if (!res.ok || cancelled) return;
        const data: Array<{
          id: number; recording_type: string; duration: number;
          created_at?: string; clear?: boolean | null;
        }> = await res.json();
        const reading = data.find((r) => r.recording_type === "reading");
        if (reading && !cancelled) {
          controller.setExisting(reading.id, reading.duration ?? 0);
          setCreatedAt(reading.created_at ?? null);
          setIsClear(reading.clear ?? null);
        }
      } catch {
        // Sem resposta, trata-se como ainda sem gravação.
      }
    };
    void loadExisting();

    return () => {
      cancelled = true;
      controller.dispose();
    };
  }, [unitId, variant, step, reviewBeforeSave, authFetch]);

  const state = useSyncExternalStore(
    recorder ? recorder.subscribe : noopSubscribe,
    recorder ? recorder.getState : idleSnapshot,
  );

  const handleToggleRecording = useCallback(() => {
    if (!recorder || !isSupported) return;
    if (state.phase === "recording" || state.phase === "requesting") recorder.stop();
    else void recorder.start();
  }, [recorder, isSupported, state.phase]);

  const handlePlayback = useCallback(() => void recorder?.togglePlayback(), [recorder]);
  const handleTakePlayback = useCallback(() => void recorder?.toggleTakePlayback(), [recorder]);
  const savedRef = useRef(options.onSaved);
  useEffect(() => {
    savedRef.current = options.onSaved;
  });
  const handleKeepTake = useCallback(async () => {
    await recorder?.keepTake();
    savedRef.current?.();
  }, [recorder]);
  const handleDiscardTake = useCallback(() => recorder?.discardTake(), [recorder]);
  const handleDelete = useCallback(() => void recorder?.remove(), [recorder]);
  const handleRetrySave = useCallback(() => void recorder?.retrySave(), [recorder]);
  const clearError = useCallback(() => recorder?.clearError(), [recorder]);
  const stopRecording = useCallback(() => {
    if (recorder?.getState().phase === "recording") recorder.stop();
  }, [recorder]);

  return {
    hasRecording: state.recordingId !== null,
    recordingDuration: state.duration,
    // Sem gravação (apagada, ou ainda por fazer) a data e o veredicto não têm
    // dono: é a leitura que os anula, para não ser preciso um efeito a limpar
    // estado (o eslint desta casa proíbe setState dentro de um efeito).
    recordingCreatedAt: state.recordingId === null ? null : createdAt,
    recordingIsClear: state.recordingId === null ? null : isClear,
    isRequestingMic: state.phase === "requesting",
    isRecording: state.phase === "recording",
    isSaving: state.phase === "saving",
    isDeleting: state.phase === "deleting",
    isPlaying: state.isPlaying,
    isLoadingPlayback: state.isLoadingPlayback,
    isSupported,
    errorKey: state.errorKey,
    hasUnsavedRecording: state.hasUnsavedRecording,
    clearError,
    handleRetrySave,
    handleToggleRecording,
    handlePlayback,
    handleDelete,
    stopRecording,
    take: state.take,
    isReviewing: state.phase === "reviewing",
    handleTakePlayback,
    handleKeepTake: () => void handleKeepTake(),
    handleDiscardTake,
  };
}
