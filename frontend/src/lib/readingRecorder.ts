/**
 * src/lib/readingRecorder.ts
 *
 * Controlador da gravação do aluno a ler o texto do Reading: pedir o
 * microfone, gravar, guardar, ouvir e apagar. Não depende do React nem do
 * browser — tudo o que toca no microfone, na rede ou no áudio chega por
 * `ReadingRecorderDeps` — para as regras poderem ser testadas sem browser.
 * O hook useReadingRecording liga-o ao React e ao browser.
 *
 * Regras:
 * - só se começa a gravar a partir de "idle"; cliques repetidos enquanto se
 *   pede o microfone, se grava, se guarda ou se apaga são ignorados;
 * - começar a gravar pára a reprodução e chama `onBeforeRecord` (por exemplo,
 *   para calar a leitura do texto em voz alta), para nenhum outro som entrar
 *   na gravação;
 * - parar enquanto se pede o microfone cancela a gravação quando a permissão
 *   chegar; o microfone é sempre libertado ao parar, ao falhar e ao
 *   descartar;
 * - uma gravação sem áudio não é enviada (erro "recordingTooShort");
 * - um envio que falha por rede, conflito ou erro do servidor é repetido uma
 *   vez sem o aluno fazer nada; se voltar a falhar, o áudio fica guardado
 *   para `retrySave` e só se perde quando o aluno começa outra gravação;
 * - a gravação só é limpa depois de o servidor confirmar que a apagou;
 * - `dispose` descarta uma gravação em curso sem a guardar e ignora as
 *   respostas que ainda cheguem.
 *
 * Os erros dividem-se em dois canais (isNoticeError): os que respondem
 * directamente a um clique do aluno (microfone, reprodução) abrem um modal;
 * os que chegam depois de o aluno ter seguido em frente (guardar, apagar,
 * gravação curta) são avisos que não interrompem (lib/noticeStore.ts).
 */

/** Fase do controlador. */
type RecorderPhase = "idle" | "requesting" | "recording" | "reviewing" | "saving" | "deleting";

/** Estado visível da gravação. */
export interface ReadingRecorderState {
  /** Em que ponto está o controlador; decide que botões aparecem. */
  phase: RecorderPhase;
  /** Id da gravação guardada, ou null sem gravação. */
  recordingId: number | null;
  /** Duração da gravação guardada, em segundos. */
  duration: number;
  /** true enquanto a gravação guardada está a tocar. */
  isPlaying: boolean;
  /** true enquanto se vai buscar o áudio ao servidor para o poder tocar. */
  isLoadingPlayback: boolean;
  /** Chave de tradução do último erro, ou null. */
  errorKey: string | null;
  /** Há uma gravação que não ficou guardada e pode ser enviada outra vez. */
  hasUnsavedRecording: boolean;
  /**
   * Tentativa acabada de gravar, à espera de o aluno decidir (só com
   * `reviewBeforeSave`): ouve-se e escolhe entre guardar e repetir. Não saiu
   * do browser — um recarregamento perde-a, e é próprio de uma tentativa.
   */
  take: { durationSeconds: number } | null;
}

/** Faixa de um stream do microfone. */
interface TrackLike {
  /** Desliga a faixa, o que apaga o indicador de microfone em uso. */
  stop: () => void;
}

/** Stream do microfone. */
export interface StreamLike {
  /** As faixas do stream, para as parar todas no fim. */
  getTracks: () => TrackLike[];
}

/** Gravador (MediaRecorder). */
export interface RecorderLike {
  /** Formato em que o browser está a gravar; segue com o áudio para o servidor. */
  mimeType: string;
  /** Chamado com cada pedaço de áudio gravado. */
  ondataavailable: ((event: { data: Blob }) => void) | null;
  /** Chamado quando a gravação termina e já não vem mais áudio. */
  onstop: (() => void) | null;
  /** Começa a gravar. */
  start: () => void;
  /** Pára de gravar; o `onstop` vem a seguir. */
  stop: () => void;
}

/** Leitor de áudio de uma gravação. */
export interface PlayerLike {
  /** Chamado quando o áudio chega ao fim sozinho. */
  onended: (() => void) | null;
  /** Chamado quando a reprodução falha. */
  onerror: (() => void) | null;
  /** Começa a tocar; a promessa falha se o browser recusar. */
  play: () => Promise<void>;
  /** Pára a reprodução onde está. */
  pause: () => void;
  /** Liberta o que o leitor criou (por exemplo, o Object URL). */
  dispose: () => void;
}

/**
 * Resultado do envio de uma gravação. `retryable`: a falha pode passar com
 * outra tentativa (rede, conflito, erro do servidor), ao contrário de um
 * pedido recusado (por exemplo, gravação demasiado grande).
 */
export type UploadResult =
  | { ok: true; id: number; duration: number }
  | { ok: false; errorKey: string; retryable: boolean };

/** Erros mostrados como aviso que não interrompe; os restantes abrem um modal. */
const NOTICE_ERROR_KEYS = new Set([
  "recordingSaveFailed",
  "recordingTooLarge",
  "recordingTooShort",
  "recordingDeleteFailed",
]);

/** true se o erro é mostrado como aviso (lib/noticeStore.ts) e não como modal. */
export function isNoticeError(errorKey: string): boolean {
  return NOTICE_ERROR_KEYS.has(errorKey);
}

/** Tudo o que o controlador precisa do browser e da API. */
export interface ReadingRecorderDeps {
  /** Pede o microfone ao browser; falha quando é recusado ou não existe. */
  getUserMedia: () => Promise<StreamLike>;
  /** Constrói o gravador por cima do stream do microfone. */
  createRecorder: (stream: StreamLike) => RecorderLike;
  /** Instante actual em milissegundos. */
  now: () => number;
  /** Envia a gravação para o servidor. */
  upload: (audio: Blob, mimeType: string, durationSeconds: number) => Promise<UploadResult>;
  /**
   * Com `true`, parar de gravar deixa a tentativa por decidir em vez de a
   * enviar logo: o aluno ouve-se e escolhe entre guardar e repetir. Com
   * `false` ou ausente, a gravação é enviada assim que termina.
   */
  reviewBeforeSave?: boolean;
  /** Apaga a gravação no servidor; true só com a remoção confirmada. */
  remove: (recordingId: number) => Promise<boolean>;
  /** Áudio da gravação, ou null se não foi possível obtê-lo. */
  fetchAudio: (recordingId: number) => Promise<Blob | null>;
  /** Constrói o leitor de áudio para ouvir uma gravação. */
  createPlayer: (audio: Blob) => PlayerLike;
  /** Chamado imediatamente antes de pedir o microfone. */
  onBeforeRecord?: () => void;
}

/** Chave de tradução do erro de getUserMedia/MediaRecorder ao começar a gravar. */
export function startErrorKey(error: unknown): string {
  const name = (error as { name?: string } | null)?.name;
  if (name === "NotAllowedError" || name === "PermissionDeniedError") return "recordingMicDenied";
  if (name === "NotFoundError") return "recordingMicNotFound";
  return "recordingStartFailed";
}

/**
 * Chave devolvida por `startErrorKey` → chave do texto mostrado ao aluno.
 * Usada por quem pede o microfone directamente, fora deste controlador: a
 * caixa de resposta do chat e a resposta falada dos exercícios de Speaking.
 */
export const MIC_ERROR_KEYS: Record<string, string> = {
  recordingMicDenied: "micAccessDenied",
  recordingMicNotFound: "micNotFound",
  recordingStartFailed: "micGenericError",
};

/** O estado com que o controlador começa, e ao qual volta depois de apagar. */
const INITIAL_STATE: ReadingRecorderState = {
  phase: "idle",
  take: null,
  recordingId: null,
  duration: 0,
  isPlaying: false,
  isLoadingPlayback: false,
  errorKey: null,
  hasUnsavedRecording: false,
};

/** Áudio de uma gravação que ainda não ficou guardada. */
interface PendingAudio {
  /** Os dados do áudio. */
  audio: Blob;
  /** O formato em que o browser gravou. */
  mimeType: string;
  /** A duração medida durante a gravação. */
  durationSeconds: number;
}

/**
 * O controlador da gravação. Guarda o estado, avisa os subscritores a cada
 * mudança, e fala com o browser e com a API só através das `deps` que recebe,
 * o que o torna testável sem microfone.
 */
export class ReadingRecorder {
  /** O estado que os subscritores lêem; só muda através do `update`. */
  private state: ReadingRecorderState = INITIAL_STATE;
  /** Quem foi avisado a cada mudança de estado. */
  private readonly listeners = new Set<() => void>();
  /** O gravador do browser enquanto a gravação decorre; null fora dela. */
  private recorder: RecorderLike | null = null;
  /** O leitor de áudio enquanto uma gravação toca; null fora disso. */
  private player: PlayerLike | null = null;
  /** Parar foi pedido enquanto se esperava pela permissão do microfone. */
  private cancelRequested = false;
  /** Última gravação que não ficou guardada, para retrySave. */
  private pending: PendingAudio | null = null;
  /** stop() já foi chamado no gravador actual e ainda não chegou o onstop. */
  private stopping = false;
  /** O controlador foi largado: deixa de haver mudanças de estado. */
  private disposed = false;

  /** O browser e a API, recebidos de fora para o controlador ser testável. */
  private readonly deps: ReadingRecorderDeps;

  /** @param deps O browser e a API que este controlador vai usar. */
  constructor(deps: ReadingRecorderDeps) {
    this.deps = deps;
  }

  /** O estado actual, para o `useSyncExternalStore` o ler. */
  getState = (): ReadingRecorderState => this.state;

  /** Regista quem quer ser avisado; devolve a função que cancela o registo. */
  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };

  /** Muda os campos indicados do estado e avisa os subscritores. */
  private update(patch: Partial<ReadingRecorderState>): void {
    if (this.disposed) return;
    this.state = { ...this.state, ...patch };
    this.listeners.forEach((listener) => listener());
  }

  /**
   * Gravação já existente no servidor (lida ao abrir o painel). Ignorada se,
   * entretanto, o aluno já começou a gravar ou já tem uma gravação.
   */
  setExisting(recordingId: number, duration: number): void {
    if (this.state.phase !== "idle" || this.state.recordingId !== null) return;
    this.update({ recordingId, duration });
  }

  /** Apaga o erro em mostra. */
  clearError(): void {
    this.update({ errorKey: null });
  }

  /** Pede o microfone e começa a gravar; sem autorização, fica o erro. */
  async start(): Promise<void> {
    if (this.disposed || this.state.phase !== "idle") return;
    this.stopPlayback();
    this.deps.onBeforeRecord?.();
    this.cancelRequested = false;
    this.pending = null;
    this.update({ phase: "requesting", errorKey: null, hasUnsavedRecording: false });

    let stream: StreamLike;
    try {
      stream = await this.deps.getUserMedia();
    } catch (error) {
      this.update({ phase: "idle", errorKey: startErrorKey(error) });
      return;
    }

    if (this.disposed || this.cancelRequested) {
      stopTracks(stream);
      this.update({ phase: "idle" });
      return;
    }

    const chunks: Blob[] = [];
    let recorder: RecorderLike;
    try {
      recorder = this.deps.createRecorder(stream);
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunks.push(event.data);
      };
      const startedAt = this.deps.now();
      recorder.onstop = () => {
        void this.finish(stream, chunks, recorder.mimeType, startedAt);
      };
      recorder.start();
    } catch (error) {
      stopTracks(stream);
      this.update({ phase: "idle", errorKey: startErrorKey(error) });
      return;
    }
    this.recorder = recorder;
    this.stopping = false;
    this.update({ phase: "recording" });
  }

  /** Pára a gravação (e guarda-a) ou cancela o pedido do microfone em curso. */
  stop(): void {
    if (this.state.phase === "requesting") {
      this.cancelRequested = true;
    } else if (this.state.phase === "recording" && this.recorder && !this.stopping) {
      this.stopping = true;
      this.recorder.stop();
    }
  }

  /**
   * Fecha a gravação: larga o microfone, mede a duração e guarda a tentativa,
   * para a enviar já ou para o aluno a rever primeiro.
   *
   * @param stream O microfone a largar.
   * @param chunks Os pedaços de áudio recolhidos durante a gravação.
   * @param mimeType O formato em que o browser gravou.
   * @param startedAt Momento (ms) em que a gravação começou.
   */
  private async finish(stream: StreamLike, chunks: Blob[], mimeType: string, startedAt: number): Promise<void> {
    stopTracks(stream);
    this.recorder = null;
    this.stopping = false;
    if (this.disposed) return;

    const durationSeconds = Math.max(0, (this.deps.now() - startedAt) / 1000);
    const type = mimeType || "audio/webm";
    const audio = new Blob(chunks, { type });
    if (audio.size === 0) {
      this.update({ phase: "idle", errorKey: "recordingTooShort" });
      return;
    }

    const pending: PendingAudio = { audio, mimeType: type, durationSeconds };
    if (this.deps.reviewBeforeSave) {
      // Fica por decidir: o aluno ouve-se e escolhe guardar ou repetir. Só o
      // que ele guarda ocupa um dos lugares do limite de gravações.
      this.pending = pending;
      this.update({ phase: "reviewing", take: { durationSeconds } });
      return;
    }
    await this.save(pending);
  }

  /** Guarda a tentativa que está em revisão. */
  async keepTake(): Promise<void> {
    if (this.disposed || this.state.phase !== "reviewing" || !this.pending) return;
    this.stopPlayback();
    await this.save(this.pending);
  }

  /** Deita fora a tentativa em revisão, sem a enviar. */
  discardTake(): void {
    if (this.disposed || this.state.phase !== "reviewing") return;
    this.stopPlayback();
    this.pending = null;
    this.update({ phase: "idle", take: null, errorKey: null });
  }

  /** Toca a tentativa em revisão (o áudio ainda está no browser). */
  async toggleTakePlayback(): Promise<void> {
    if (this.disposed || this.state.phase !== "reviewing" || !this.pending) return;
    if (this.state.isPlaying) {
      this.stopPlayback();
      return;
    }
    await this.playBlob(this.pending.audio);
  }

  /** Envia a gravação, repetindo uma vez as falhas que podem passar. */
  private async save(pending: PendingAudio): Promise<void> {
    this.update({ phase: "saving", errorKey: null, hasUnsavedRecording: false });
    let result = await this.uploadOnce(pending);
    if (!result.ok && result.retryable && !this.disposed) {
      result = await this.uploadOnce(pending);
    }
    if (result.ok) {
      this.pending = null;
      this.update({ phase: "idle", take: null, recordingId: result.id, duration: result.duration });
    } else {
      this.pending = result.retryable ? pending : null;
      this.update({ phase: "idle", errorKey: result.errorKey, hasUnsavedRecording: this.pending !== null });
    }
  }

  /** Uma única tentativa de envio; um erro do próprio pedido conta como falha repetível. */
  private async uploadOnce(pending: PendingAudio): Promise<UploadResult> {
    try {
      return await this.deps.upload(pending.audio, pending.mimeType, pending.durationSeconds);
    } catch {
      return { ok: false, errorKey: "recordingSaveFailed", retryable: true };
    }
  }

  /** Envia outra vez a gravação que não ficou guardada. */
  async retrySave(): Promise<void> {
    if (this.disposed || this.state.phase !== "idle" || !this.pending) return;
    await this.save(this.pending);
  }

  /** Toca a gravação guardada, ou pausa-a se já estiver a tocar. */
  async togglePlayback(): Promise<void> {
    const { recordingId, phase, isPlaying, isLoadingPlayback } = this.state;
    if (this.disposed || recordingId === null || phase !== "idle" || isLoadingPlayback) return;
    if (isPlaying) {
      this.stopPlayback();
      return;
    }

    this.update({ isLoadingPlayback: true, errorKey: null });
    let audio: Blob | null;
    try {
      audio = await this.deps.fetchAudio(recordingId);
    } catch {
      audio = null;
    }
    if (this.disposed) return;
    if (!audio || this.state.recordingId !== recordingId || this.state.phase !== "idle") {
      this.update({ isLoadingPlayback: false, errorKey: audio ? null : "recordingPlayFailed" });
      return;
    }

    await this.playBlob(audio);
  }

  /** Monta o leitor de um blob e toca-o; partilhado pela gravação guardada e pela tentativa. */
  private async playBlob(audio: Blob): Promise<void> {
    const player = this.deps.createPlayer(audio);
    player.onended = () => {
      if (this.player === player) this.stopPlayback();
    };
    player.onerror = () => {
      if (this.player !== player) return;
      this.stopPlayback();
      this.update({ errorKey: "recordingPlayFailed" });
    };
    this.player = player;
    try {
      await player.play();
      this.update({ isLoadingPlayback: false, isPlaying: this.player === player });
    } catch {
      this.stopPlayback();
      this.update({ isLoadingPlayback: false, errorKey: "recordingPlayFailed" });
    }
  }

  /** Pára e liberta o leitor, se existir. */
  stopPlayback(): void {
    const player = this.player;
    this.player = null;
    if (player) {
      player.onended = null;
      player.onerror = null;
      player.pause();
      player.dispose();
    }
    if (this.state.isPlaying) this.update({ isPlaying: false });
  }

  /** Apaga a gravação guardada; só a limpa com a remoção confirmada. */
  async remove(): Promise<void> {
    const { recordingId, phase } = this.state;
    if (this.disposed || recordingId === null || phase !== "idle") return;
    this.stopPlayback();
    this.update({ phase: "deleting", errorKey: null });
    let removed: boolean;
    try {
      removed = await this.deps.remove(recordingId);
    } catch {
      removed = false;
    }
    if (removed) {
      this.update({ phase: "idle", recordingId: null, duration: 0 });
    } else {
      this.update({ phase: "idle", errorKey: "recordingDeleteFailed" });
    }
  }

  /**
   * Descarta tudo: pára a reprodução, pára a gravação em curso sem a guardar
   * e liberta o microfone. Depois disto o controlador não faz nada.
   */
  dispose(): void {
    this.stopPlayback();
    this.disposed = true;
    this.cancelRequested = true;
    this.pending = null;
    const recorder = this.recorder;
    this.recorder = null;
    recorder?.stop();
    this.listeners.clear();
  }
}

/** Pára todas as faixas do stream, largando o microfone. */
function stopTracks(stream: StreamLike): void {
  stream.getTracks().forEach((track) => track.stop());
}
