/**
 * src/tests/readingRecorder.test.ts
 *
 * Fixa as regras de lib/readingRecorder.ts (gravação do aluno a ler o texto
 * do Reading) com um microfone, um gravador, uma API e um leitor falsos.
 */
import { describe, it, expect } from "vitest";
import {
  ReadingRecorder,
  isNoticeError,
  startErrorKey,
  type PlayerLike,
  type ReadingRecorderDeps,
  type RecorderLike,
  type StreamLike,
  type UploadResult,
} from "../lib/readingRecorder";

/** Promessa que o teste resolve quando quiser. */
function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (error: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

/** Espera que as promessas já resolvidas corram, antes de verificar o resultado. */
const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

/** O ambiente falso do gravador: o que lhe é dado e o que ele fez. */
interface Harness {
  /** As dependências entregues ao gravador. */
  deps: ReadingRecorderDeps;
  /** Quantas vezes cada operação foi pedida. */
  counts: {
    /** Pedidos de acesso ao microfone. */
    getUserMedia: number;
    /** Faixas de áudio fechadas no fim de uma gravação. */
    tracksStopped: number;
    /** Gravadores criados. */
    recorders: number;
    /** Envios do áudio para o servidor. */
    uploads: number;
    /** Chamadas ao aviso de que vai começar a gravar. */
    beforeRecord: number;
    /** Pausas pedidas ao leitor de áudio. */
    pauses: number;
    /** Leitores de áudio deitados fora. */
    playerDisposals: number;
  };
  /** Bytes que o gravador falso entrega ao parar. */
  recordedBytes: string;
  /** O que o envio falso devolve quando corre bem. */
  uploadResult: UploadResult;
  /** Erro que o envio falso lança, em vez de devolver uploadResult. */
  uploadError: unknown;
  /** O que a remoção falsa devolve. */
  removeResult: boolean;
  /** O áudio guardado pelo último envio. */
  audio: Blob | null;
  /** Relógio em milissegundos, avançado à mão pelos testes. */
  clock: number;
  /** Trava que segura o acesso ao microfone até o teste o soltar. */
  micGate: ReturnType<typeof deferred<StreamLike>> | null;
  /** Erro com que o acesso ao microfone falha, quando o teste o quer. */
  micError: unknown;
}

/** Monta o ambiente falso com os valores de partida. */
function harness(): Harness {
  const h: Harness = {
    counts: { getUserMedia: 0, tracksStopped: 0, recorders: 0, uploads: 0, beforeRecord: 0, pauses: 0, playerDisposals: 0 },
    recordedBytes: "audio",
    uploadResult: { ok: true, id: 7, duration: 4 },
    uploadError: null,
    removeResult: true,
    audio: new Blob(["audio"]),
    clock: 1000,
    micGate: null,
    micError: null,
    deps: null as unknown as ReadingRecorderDeps,
  };
  const stream: StreamLike = { getTracks: () => [{ stop: () => void h.counts.tracksStopped++ }] };
  h.deps = {
    getUserMedia: async () => {
      h.counts.getUserMedia++;
      if (h.micError) throw h.micError;
      if (h.micGate) return h.micGate.promise;
      return stream;
    },
    createRecorder: () => {
      h.counts.recorders++;
      const recorder: RecorderLike = {
        mimeType: "audio/webm",
        ondataavailable: null,
        onstop: null,
        start: () => undefined,
        stop: () => {
          if (h.recordedBytes) recorder.ondataavailable?.({ data: new Blob([h.recordedBytes]) });
          setTimeout(() => recorder.onstop?.(), 0);
        },
      };
      return recorder;
    },
    now: () => h.clock,
    upload: async () => {
      h.counts.uploads++;
      if (h.uploadError) throw h.uploadError;
      return h.uploadResult;
    },
    remove: async () => h.removeResult,
    fetchAudio: async () => h.audio,
    createPlayer: () => {
      const player: PlayerLike = {
        onended: null,
        onerror: null,
        play: async () => undefined,
        pause: () => void h.counts.pauses++,
        dispose: () => void h.counts.playerDisposals++,
      };
      return player;
    },
    onBeforeRecord: () => void h.counts.beforeRecord++,
  };
  return h;
}

/** Grava uma vez durante os segundos dados e espera pelo fim do processamento. */
async function recordOnce(recorder: ReadingRecorder, h: Harness, seconds = 4) {
  await recorder.start();
  h.clock += seconds * 1000;
  recorder.stop();
  await flush();
  await flush();
}

describe("ReadingRecorder", () => {
  it("grava, liberta o microfone e guarda a gravação", async () => {
    const h = harness();
    const recorder = new ReadingRecorder(h.deps);
    await recordOnce(recorder, h);
    const state = recorder.getState();
    expect(state.phase).toBe("idle");
    expect(state.recordingId).toBe(7);
    expect(state.duration).toBe(4);
    expect(state.errorKey).toBe(null);
    expect(h.counts.tracksStopped).toBe(1);
    expect(h.counts.uploads).toBe(1);
    expect(h.counts.beforeRecord).toBe(1);
  });

  it("gravar de novo pára a reprodução da gravação anterior antes de pedir o microfone", async () => {
    const h = harness();
    const recorder = new ReadingRecorder(h.deps);
    recorder.setExisting(3, 13);
    await recorder.togglePlayback();
    expect(recorder.getState().isPlaying).toBe(true);

    h.uploadResult = { ok: true, id: 3, duration: 5 };
    await recordOnce(recorder, h, 5);
    expect(h.counts.pauses).toBe(1);
    expect(h.counts.playerDisposals).toBe(1);
    const state = recorder.getState();
    expect(state.isPlaying).toBe(false);
    expect(state.recordingId).toBe(3);
    expect(state.duration).toBe(5);

    await recorder.togglePlayback();
    expect(recorder.getState().isPlaying).toBe(true);
  });

  it("ignora cliques repetidos enquanto espera pela permissão do microfone", async () => {
    const h = harness();
    h.micGate = deferred<StreamLike>();
    const recorder = new ReadingRecorder(h.deps);
    const first = recorder.start();
    void recorder.start();
    void recorder.start();
    expect(recorder.getState().phase).toBe("requesting");
    h.micGate.resolve({ getTracks: () => [{ stop: () => void h.counts.tracksStopped++ }] });
    await first;
    expect(h.counts.getUserMedia).toBe(1);
    expect(h.counts.recorders).toBe(1);
    expect(recorder.getState().phase).toBe("recording");
  });

  it("parar enquanto espera pela permissão cancela e liberta o microfone", async () => {
    const h = harness();
    h.micGate = deferred<StreamLike>();
    const recorder = new ReadingRecorder(h.deps);
    const started = recorder.start();
    recorder.stop();
    h.micGate.resolve({ getTracks: () => [{ stop: () => void h.counts.tracksStopped++ }] });
    await started;
    expect(recorder.getState().phase).toBe("idle");
    expect(h.counts.recorders).toBe(0);
    expect(h.counts.tracksStopped).toBe(1);
  });

  it("paragens repetidas guardam uma só vez", async () => {
    const h = harness();
    const recorder = new ReadingRecorder(h.deps);
    await recorder.start();
    recorder.stop();
    recorder.stop();
    await flush();
    await flush();
    expect(h.counts.uploads).toBe(1);
  });

  it("uma gravação sem áudio não é enviada", async () => {
    const h = harness();
    h.recordedBytes = "";
    const recorder = new ReadingRecorder(h.deps);
    await recordOnce(recorder, h);
    expect(h.counts.uploads).toBe(0);
    expect(recorder.getState().errorKey).toBe("recordingTooShort");
    expect(recorder.getState().phase).toBe("idle");
  });

  it("um envio recusado não é repetido nem guardado e mantém a gravação anterior", async () => {
    const h = harness();
    const recorder = new ReadingRecorder(h.deps);
    recorder.setExisting(3, 13);
    h.uploadResult = { ok: false, errorKey: "recordingTooLarge", retryable: false };
    await recordOnce(recorder, h);
    const state = recorder.getState();
    expect(h.counts.uploads).toBe(1);
    expect(state.recordingId).toBe(3);
    expect(state.duration).toBe(13);
    expect(state.errorKey).toBe("recordingTooLarge");
    expect(state.hasUnsavedRecording).toBe(false);
    recorder.clearError();
    expect(recorder.getState().errorKey).toBe(null);
  });

  it("uma falha que pode passar é repetida uma vez sem o aluno fazer nada", async () => {
    const h = harness();
    const recorder = new ReadingRecorder(h.deps);
    const results: UploadResult[] = [
      { ok: false, errorKey: "recordingSaveFailed", retryable: true },
      { ok: true, id: 9, duration: 4 },
    ];
    h.deps.upload = async () => {
      h.counts.uploads++;
      return results.shift() as UploadResult;
    };
    await recordOnce(recorder, h);
    expect(h.counts.uploads).toBe(2);
    expect(recorder.getState().recordingId).toBe(9);
    expect(recorder.getState().errorKey).toBe(null);
  });

  it("depois de duas falhas guarda o áudio para retrySave; gravar de novo descarta-o", async () => {
    const h = harness();
    h.uploadError = new Error("rede");
    const recorder = new ReadingRecorder(h.deps);
    await recordOnce(recorder, h);
    expect(h.counts.uploads).toBe(2);
    expect(recorder.getState().errorKey).toBe("recordingSaveFailed");
    expect(recorder.getState().hasUnsavedRecording).toBe(true);

    h.uploadError = null;
    await recorder.retrySave();
    expect(h.counts.uploads).toBe(3);
    expect(recorder.getState().recordingId).toBe(7);
    expect(recorder.getState().hasUnsavedRecording).toBe(false);
    expect(recorder.getState().errorKey).toBe(null);

    h.uploadError = new Error("rede");
    await recordOnce(recorder, h);
    expect(recorder.getState().hasUnsavedRecording).toBe(true);
    h.micGate = deferred<StreamLike>();
    void recorder.start();
    expect(recorder.getState().hasUnsavedRecording).toBe(false);
    await recorder.retrySave();
    expect(h.counts.uploads).toBe(5);
  });

  it("separa os erros de aviso dos de modal", () => {
    expect(isNoticeError("recordingSaveFailed")).toBe(true);
    expect(isNoticeError("recordingTooLarge")).toBe(true);
    expect(isNoticeError("recordingTooShort")).toBe(true);
    expect(isNoticeError("recordingDeleteFailed")).toBe(true);
    expect(isNoticeError("recordingMicDenied")).toBe(false);
    expect(isNoticeError("recordingMicNotFound")).toBe(false);
    expect(isNoticeError("recordingStartFailed")).toBe(false);
    expect(isNoticeError("recordingPlayFailed")).toBe(false);
  });

  it("só limpa a gravação com a remoção confirmada pelo servidor", async () => {
    const h = harness();
    const recorder = new ReadingRecorder(h.deps);
    recorder.setExisting(3, 13);
    h.removeResult = false;
    await recorder.remove();
    expect(recorder.getState().recordingId).toBe(3);
    expect(recorder.getState().errorKey).toBe("recordingDeleteFailed");

    h.removeResult = true;
    await recorder.remove();
    expect(recorder.getState().recordingId).toBe(null);
    expect(recorder.getState().duration).toBe(0);
  });

  it("dispose a meio da gravação liberta o microfone e não envia nada", async () => {
    const h = harness();
    const recorder = new ReadingRecorder(h.deps);
    await recorder.start();
    recorder.dispose();
    await flush();
    await flush();
    expect(h.counts.tracksStopped).toBe(1);
    expect(h.counts.uploads).toBe(0);
  });

  it("dispose enquanto espera pela permissão liberta o microfone quando ela chega", async () => {
    const h = harness();
    h.micGate = deferred<StreamLike>();
    const recorder = new ReadingRecorder(h.deps);
    const started = recorder.start();
    recorder.dispose();
    h.micGate.resolve({ getTracks: () => [{ stop: () => void h.counts.tracksStopped++ }] });
    await started;
    expect(h.counts.recorders).toBe(0);
    expect(h.counts.tracksStopped).toBe(1);
  });

  it("a gravação lida do servidor não substitui uma gravação acabada de fazer", async () => {
    const h = harness();
    const recorder = new ReadingRecorder(h.deps);
    await recordOnce(recorder, h);
    recorder.setExisting(3, 13);
    expect(recorder.getState().recordingId).toBe(7);
  });

  it("sem áudio para tocar indica recordingPlayFailed", async () => {
    const h = harness();
    h.audio = null;
    const recorder = new ReadingRecorder(h.deps);
    recorder.setExisting(3, 13);
    await recorder.togglePlayback();
    expect(recorder.getState().isPlaying).toBe(false);
    expect(recorder.getState().isLoadingPlayback).toBe(false);
    expect(recorder.getState().errorKey).toBe("recordingPlayFailed");
  });

  it("traduz os erros do microfone", async () => {
    expect(startErrorKey({ name: "NotAllowedError" })).toBe("recordingMicDenied");
    expect(startErrorKey({ name: "PermissionDeniedError" })).toBe("recordingMicDenied");
    expect(startErrorKey({ name: "NotFoundError" })).toBe("recordingMicNotFound");
    expect(startErrorKey(new Error("x"))).toBe("recordingStartFailed");

    const h = harness();
    h.micError = { name: "NotAllowedError" };
    const recorder = new ReadingRecorder(h.deps);
    await recorder.start();
    expect(recorder.getState().phase).toBe("idle");
    expect(recorder.getState().errorKey).toBe("recordingMicDenied");
  });

  // ─── REVISÃO ANTES DE GUARDAR ──────────────────────────────────────────────
  // Na lição, parar de gravar deixa a tentativa por decidir: o aluno ouve-se e
  // escolhe guardar ou repetir. Só o que ele guarda sobe, e por isso só o que
  // ele guarda ocupa um dos lugares.

  it("com revisão, parar de gravar não envia nada — fica à espera da decisão", async () => {
    const h = harness();
    const recorder = new ReadingRecorder({ ...h.deps, reviewBeforeSave: true });
    await recordOnce(recorder, h);
    const state = recorder.getState();
    expect(state.phase).toBe("reviewing");
    expect(state.take?.durationSeconds).toBe(4);
    expect(h.counts.uploads).toBe(0);
    expect(state.recordingId).toBe(null);
    // O microfone é libertado na mesma: a tentativa já está gravada.
    expect(h.counts.tracksStopped).toBe(1);
  });

  it("guardar a tentativa envia-a uma vez e volta ao início", async () => {
    const h = harness();
    const recorder = new ReadingRecorder({ ...h.deps, reviewBeforeSave: true });
    await recordOnce(recorder, h);
    await recorder.keepTake();
    expect(h.counts.uploads).toBe(1);
    expect(recorder.getState().phase).toBe("idle");
    expect(recorder.getState().recordingId).toBe(7);
    expect(recorder.getState().take).toBe(null);
  });

  it("repetir deita a tentativa fora sem a enviar", async () => {
    const h = harness();
    const recorder = new ReadingRecorder({ ...h.deps, reviewBeforeSave: true });
    await recordOnce(recorder, h);
    recorder.discardTake();
    expect(h.counts.uploads).toBe(0);
    expect(recorder.getState().phase).toBe("idle");
    expect(recorder.getState().take).toBe(null);
    // E depois de a deitar fora consegue gravar outra vez.
    await recordOnce(recorder, h);
    expect(recorder.getState().phase).toBe("reviewing");
  });

  it("a tentativa ouve-se sem ir buscar nada ao servidor", async () => {
    const h = harness();
    const recorder = new ReadingRecorder({ ...h.deps, reviewBeforeSave: true });
    await recordOnce(recorder, h);
    await recorder.toggleTakePlayback();
    expect(recorder.getState().isPlaying).toBe(true);
    expect(h.counts.uploads).toBe(0);
  });

  it("sem revisão continua a guardar ao parar — é o que o painel antigo espera", async () => {
    const h = harness();
    const recorder = new ReadingRecorder(h.deps);
    await recordOnce(recorder, h);
    expect(recorder.getState().phase).toBe("idle");
    expect(recorder.getState().take).toBe(null);
    expect(h.counts.uploads).toBe(1);
  });

});
