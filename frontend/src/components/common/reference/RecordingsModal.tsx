/**
 * src/components/common/reference/RecordingsModal.tsx
 *
 * As gravações do aluno numa tabela, dentro de um modal — nunca inline na
 * conversa nem na página. Uma linha por gravação: número, data, duração,
 * ouvir, analisar a pronúncia e apagar.
 *
 * Abre de dois sítios, com o mesmo comportamento: do bloco de gravação, durante
 * a lição, e da zona "As tuas gravações" do modal do step, depois. É a lição a
 * única janela para gravar — uma lição do roadmap não se repete —, por isso
 * gerir as gravações tem de ser possível enquanto ela decorre.
 *
 * A análise de pronúncia **só corre quando o aluno carrega no botão**
 * (POST /api/recordings/<id>/clarity/): o Whisper leva segundos e não pode
 * estar dentro de um pedido que ele não pediu. O veredicto fica guardado, por
 * isso carregar outra vez é imediato. É veredicto, nunca nota — "percebi-te",
 * "diz outra vez mais devagar", ou nada quando não se sabe.
 *
 * Apagar só retira a linha quando o servidor confirma: se o pedido falhar, a
 * gravação fica na lista e aparece um aviso por cima dela.
 */
import React, { useCallback, useEffect, useRef, useState } from "react";
import { Loader2, Mic, Pause, Play, Trash2 } from "lucide-react";
import { useAuthFetch } from "../../../hooks/auth/useAuthFetch";
import { useTranslation } from "../../../hooks/i18n/useTranslation";
import { API_BASE_URL } from "../../../lib/api";
import { claimAudio, releaseAudio } from "../../../lib/audioBus";
import { Modal, MODAL_LOADING_DURATION } from "../../common/Modal";
import { formatDuration } from "../../../lib/recordingDuration";

/** Uma gravação, tal como vem de GET /api/recordings/. */
export interface SavedRecording {
  /** Chave primária; usada nos pedidos de análise e de apagar. */
  id: number;
  /** "reading" ou "speaking". */
  recording_type: string;
  /** Duração em segundos. */
  duration: number;
  /** Data de criação em ISO 8601. */
  created_at: string;
  /** Veredicto da pronúncia: true clara, false por repetir, null por analisar. */
  clear: boolean | null;
  /**
   * Porque é que a análise não decidiu, quando foi pedida e deu "não sei":
   * "too_short" ou "unavailable". null enquanto ninguém a pediu — é o que
   * distingue "ainda não analisada" de "analisada e sem resposta", que o
   * `clear` a null sozinho não separa.
   *
   * Só existe no browser: o servidor manda-o na resposta da análise e não o
   * guarda, porque na leitura seguinte a gravação é analisada de novo.
   */
  unknownReason?: string | null;
  /** Sempre null: nenhuma gravação é servida pelo URL do storage. */
  audio_file: string | null;
  /** Endpoint autenticado que devolve os bytes da gravação, já decifrados. */
  play_url: string | null;
}

/**
 * Carrega a lista ao abrir e desenha uma linha por gravação. Cada linha toca,
 * analisa e apaga a sua; só uma toca de cada vez.
 */
export const RecordingsModal: React.FC<{
  /** Modal visível; a lista é recarregada de cada vez que passa a true. */
  isOpen: boolean;
  /** Fechar o modal; a leitura em curso é calada. */
  onClose: () => void;
  /** Código da unidade a filtrar. */
  unitId: string;
  /** Variante do inglês da conta ("uk" ou "us"). */
  variant: string;
  /** Step da lição ("reading"), ou "" para as do Practice. */
  step?: string;
  /** Um exercício oral só; omitido traz as da unidade. */
  exerciseKey?: string;
  /** "reading" ou "speaking"; omitido traz as duas. */
  recordingType?: string;
  /** Uma gravação foi apagada (o bloco da lição volta a poder gravar). */
  onChanged?: () => void;
}> = ({ isOpen, onClose, unitId, variant, step, exerciseKey, recordingType, onChanged }) => {
  const authFetch = useAuthFetch();
  const { t, lang } = useTranslation();
  /** Ecrã de carregamento por cima da lista. */
  const [loading, setLoading] = useState(true);
  /** Gravações a desenhar, pela ordem que o servidor devolveu. */
  const [rows, setRows] = useState<SavedRecording[]>([]);
  /** O pedido da lista falhou — mostra a mensagem de erro em vez da tabela. */
  const [failed, setFailed] = useState(false);
  /** O último apagar falhou — mostra um aviso por cima da lista, que fica. */
  const [deleteFailed, setDeleteFailed] = useState(false);
  /** Id da linha com um pedido a decorrer (tocar, analisar ou apagar). */
  const [busyId, setBusyId] = useState<number | null>(null);
  /** Id da gravação a tocar, ou null. */
  const [playingId, setPlayingId] = useState<number | null>(null);
  /** O `Audio` em uso; null quando não há nada a tocar. */
  const playerRef = useRef<HTMLAudioElement | null>(null);
  // O barramento de áudio guarda a função que cala isto (lib/audioBus.ts). Tem
  // de ser a mesma referência a entrar e a sair, por isso passa por uma ref.
  const stopPlaybackRef = useRef<() => void>(() => undefined);
  /** O `onChanged` mais recente, para o apagar não depender da referência da prop. */
  const changedRef = useRef(onChanged);
  useEffect(() => {
    changedRef.current = onChanged;
  });

  /**
   * Pára a leitura, larga o barramento de áudio e revoga o URL do blob quando
   * os bytes vieram de um pedido autenticado.
   */
  const stopPlayback = useCallback(() => {
    const player = playerRef.current;
    playerRef.current = null;
    setPlayingId(null);
    releaseAudio(stopPlaybackRef.current);
    if (!player) return;
    player.pause();
    const source = player.getAttribute("src");
    player.removeAttribute("src");
    if (source?.startsWith("blob:")) URL.revokeObjectURL(source);
  }, []);

  // A ref só se toca fora do desenho (regra do eslint desta casa).
  useEffect(() => {
    stopPlaybackRef.current = stopPlayback;
  }, [stopPlayback]);

  /**
   * Vai buscar as gravações a GET /api/recordings/ com os filtros das props.
   * Uma falha esvazia a lista e liga `failed`.
   */
  const load = useCallback(async () => {
    setFailed(false);
    try {
      const params = new URLSearchParams({ unit_id: unitId, variant });
      if (step !== undefined) params.set("step", step);
      if (exerciseKey !== undefined) params.set("exercise_key", exerciseKey);
      if (recordingType) params.set("recording_type", recordingType);
      const res = await authFetch(`/api/recordings/?${params.toString()}`);
      if (!res.ok) throw new Error(String(res.status));
      const data = (await res.json()) as SavedRecording[];
      setRows(Array.isArray(data) ? data : []);
    } catch {
      setRows([]);
      setFailed(true);
    }
  }, [authFetch, unitId, variant, step, exerciseKey, recordingType]);

  useEffect(() => {
    if (!isOpen) return;
    let cancelled = false;
    /** Temporizador que tira o ecrã de carregamento; cancelado ao fechar. */
    let loaderTimer: number | undefined;
    const run = async () => {
      setLoading(true);
      await load();
      if (!cancelled) loaderTimer = window.setTimeout(() => setLoading(false), MODAL_LOADING_DURATION);
    };
    void run();
    // Fechar o modal, ou desmontá-lo, cala a gravação que esteja a tocar e
    // cancela o temporizador do ecrã de carregamento — sem isto, um
    // temporizador de uma abertura anterior tirava o ecrã de carregamento da
    // abertura seguinte. Fica na limpeza deste efeito, e não num efeito
    // próprio, para não haver setState no corpo de um efeito.
    return () => {
      cancelled = true;
      if (loaderTimer !== undefined) window.clearTimeout(loaderTimer);
      stopPlayback();
    };
  }, [isOpen, load, stopPlayback]);

  /**
   * Toca a gravação da linha, ou pára-a se for a que já está a tocar. As
   * encriptadas são descarregadas por `play_url` e tocadas a partir de um blob.
   */
  const play = async (row: SavedRecording) => {
    if (playingId === row.id) {
      stopPlayback();
      return;
    }
    stopPlayback();
    setBusyId(row.id);
    try {
      let source: string;
      if (row.play_url) {
        // A leitura está encriptada em repouso: os bytes vêm de um pedido
        // autenticado, nunca de um <audio src> apontado ao endpoint.
        const res = await authFetch(row.play_url);
        if (!res.ok) return;
        source = URL.createObjectURL(await res.blob());
      } else if (row.audio_file) {
        source = `${API_BASE_URL}${row.audio_file}`;
      } else {
        return;
      }
      const player = new Audio(source);
      player.onended = () => stopPlayback();
      player.onerror = () => stopPlayback();
      claimAudio(stopPlaybackRef.current);
      playerRef.current = player;
      await player.play();
      setPlayingId(row.id);
    } catch {
      stopPlayback();
    } finally {
      setBusyId(null);
    }
  };

  /**
   * Pede a análise da pronúncia (POST /api/recordings/<id>/clarity/) e escreve
   * o veredicto nessa linha.
   */
  const analyse = async (row: SavedRecording) => {
    setBusyId(row.id);
    try {
      const res = await authFetch(`/api/recordings/${row.id}/clarity/`, { method: "POST" });
      const data: { clear?: boolean | null; reason?: string } | null = res.ok
        ? await res.json()
        : null;
      const clear = data?.clear ?? null;
      // O motivo guarda-se ao lado do veredicto: sem ele, um "não sei" é um
      // nulo igual ao de "ainda não analisada" e a linha não muda ao clique.
      setRows((current) =>
        current.map((item) =>
          item.id === row.id
            ? { ...item, clear, unknownReason: clear === null ? data?.reason || "unavailable" : null }
            : item,
        ),
      );
    } catch {
      setRows((current) =>
        current.map((item) =>
          item.id === row.id ? { ...item, unknownReason: "unavailable" } : item,
        ),
      );
    } finally {
      setBusyId(null);
    }
  };

  /**
   * Apaga a gravação. Só recarrega a lista e avisa o componente que abriu o
   * modal quando o servidor confirma: se o pedido falhar, a linha fica onde
   * está e o bloco de gravação da lição não é destrancado por engano.
   */
  const remove = async (row: SavedRecording) => {
    setBusyId(row.id);
    setDeleteFailed(false);
    try {
      if (playingId === row.id) stopPlayback();
      const res = await authFetch("/api/recordings/delete/", {
        method: "POST",
        json: { recording_id: row.id },
      });
      if (!res.ok) {
        setDeleteFailed(true);
        return;
      }
      await load();
      changedRef.current?.();
    } catch {
      setDeleteFailed(true);
    } finally {
      setBusyId(null);
    }
  };

  /**
   * Texto do veredicto da pronúncia, ou null enquanto não foi analisada.
   *
   * Um "não sei" com motivo também é texto: diz porque não se conseguiu
   * decidir, e o botão volta a aparecer ao lado para se tentar de novo.
   */
  const verdict = (row: SavedRecording) => {
    if (row.clear === null) {
      if (!row.unknownReason) return null;
      return (
        <span className="text-white/80">
          {t(row.unknownReason === "too_short" ? "recordingClarityTooShort" : "recordingClarityUnavailable")}
        </span>
      );
    }
    return (
      <span className={row.clear ? "text-emerald-200" : "text-amber-200"}>
        {row.clear ? t("recordingClear") : t("recordingNotClear")}
      </span>
    );
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      loading={loading}
      loadingTitle={t("recordingsLoading")}
      labelledBy="recordings-modal-title"
      size="full"
      showCloseButton
    >

      <div className="mb-6 flex items-center gap-4">
        <div className="resource-icon-badge-blue">
          <Mic size={22} aria-hidden="true" />
        </div>
        <h2 id="recordings-modal-title" className="section-title">
          {t("yourRecordings")}
        </h2>
      </div>

      {deleteFailed && (
        <p role="alert" className="mb-3 text-sm font-bold text-red-300">
          {t("recordingsFailed")}
        </p>
      )}

      {failed ? (
        <p role="alert" className="py-12 text-center text-white/90">
          {t("recordingsFailed")}
        </p>
      ) : rows.length === 0 ? (
        <p className="py-12 text-center italic text-white/80">{t("recordingsEmpty")}</p>
      ) : (
        <ul className="space-y-3">
          {rows.map((row, index) => (
            <li
              key={row.id}
              className="flex flex-wrap items-center gap-3 rounded-2xl border border-white/10 bg-black/20 p-4"
            >
              {/* A numeração é do ecrã: o `order` da base de dados continua a
                  crescer, e reaproveitá-lo obrigaria a mexer noutras linhas. */}
              <span className="text-sm font-black text-white">{index + 1}</span>
              <button
                type="button"
                onClick={() => void play(row)}
                disabled={busyId === row.id && playingId !== row.id}
                aria-pressed={playingId === row.id}
                aria-label={t(playingId === row.id ? "pauseRecording" : "listenRecording").replace(
                  "{duration}",
                  formatDuration(row.duration),
                )}
                className={`flex min-h-11 items-center gap-2 rounded-xl border px-3 text-xs font-bold uppercase tracking-wider transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${
                  playingId === row.id
                    ? "border-emerald-300/70 bg-emerald-800 text-white"
                    : "border-white/40 bg-white/5 text-white hover:bg-white/10"
                }`}
              >
                {busyId === row.id && playingId !== row.id ? (
                  <Loader2 size={14} className="animate-spin" aria-hidden="true" />
                ) : playingId === row.id ? (
                  <Pause size={14} aria-hidden="true" />
                ) : (
                  <Play size={14} aria-hidden="true" />
                )}
                {formatDuration(row.duration)}
              </button>
              <span className="text-sm text-white/80">{new Date(row.created_at).toLocaleDateString(lang)}</span>

              {/* Sem veredicto, o botão. Com um "não sei", o motivo **e** o
                  botão: a análise pode correr bem à segunda, e o aluno fica a
                  saber porquê em vez de carregar num botão sem sinal. */}
              {row.clear === null ? (
                <div className="flex flex-wrap items-center gap-3">
                  {row.unknownReason && (
                    <span className="text-sm font-bold">{verdict(row)}</span>
                  )}
                  <button
                    type="button"
                    onClick={() => void analyse(row)}
                    disabled={busyId === row.id}
                    className="flex min-h-11 items-center gap-2 rounded-xl border border-white/40 bg-white/5 px-3 text-xs font-bold uppercase tracking-wider text-white transition-colors hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {busyId === row.id && <Loader2 size={14} className="animate-spin" aria-hidden="true" />}
                    {t(row.unknownReason ? "retry" : "analysePronunciation")}
                  </button>
                </div>
              ) : (
                <span className="text-sm font-bold">{verdict(row)}</span>
              )}

              <button
                type="button"
                onClick={() => void remove(row)}
                disabled={busyId === row.id}
                aria-label={t("deleteRecording")}
                className="ml-auto flex h-11 w-11 items-center justify-center rounded-xl border border-white/40 bg-white/5 text-white transition-colors hover:border-red-200/70 hover:text-red-200 disabled:cursor-not-allowed disabled:opacity-60"
              >
                <Trash2 size={14} aria-hidden="true" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </Modal>
  );
};
