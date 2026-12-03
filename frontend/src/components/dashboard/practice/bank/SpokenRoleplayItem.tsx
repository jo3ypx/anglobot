/**
 * src/components/dashboard/practice/bank/SpokenRoleplayItem.tsx
 *
 * Parte oral de uma secção de speaking do banco do Practice
 * (exercise_type "spoken_roleplay"): a situação e os papéis da fixture, as
 * expressões a usar, o botão que lê a conversa modelo em voz alta, e a
 * conversa por fases — o bot fala, o aluno grava, a transcrição fica à vista.
 *
 * Divisão de trabalho: a fala do bot vem de
 * POST /api/practice/speaking/turn/ e o resumo do fim de
 * POST /api/practice/speaking/finish/, contado pelo código. O componente não
 * decide nada sobre o desempenho: mostra o que o servidor devolve.
 *
 * Gravar e transcrever reaproveitam o SpeechToTextField das avaliações, com o
 * endpoint do chat; a transcrição de cada fase não é editável (para mudar,
 * grava-se outra vez, como no Speaking do exame). Cada gravação é guardada em
 * "As minhas gravações" (POST /api/recordings/save/) e os ids vão no fecho,
 * para o servidor decidir se a fala foi percebida; o fecho espera pelos
 * uploads em curso, que são mais lentos do que os turnos.
 *
 * Numa lição com guião, `requests` troca os dois endpoints do Practice pelas
 * acções do motor das lições (spoken_turn / spoken_finish), `finalActions`
 * substitui os botões do fim ("Continuar") e `initialSummary` mostra o resumo
 * já feito quando o aluno volta ao step. As gravações são guardadas na mesma,
 * marcadas com o `step` de onde vieram, e aparecem no modal desse step — nunca
 * no Practice. O que a lição não faz é mandar os ids no fecho,
 * porque não avalia a pronúncia: o resumo dela conta as expressões ditas.
 */
import React, { useCallback, useRef, useState } from "react";
import { Check, Loader2, Play, RotateCcw, Square } from "lucide-react";
import { useAuthFetch } from "../../../../hooks/auth/useAuthFetch";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import { BOT_VOICES } from "../../../../lib/botVoices";
import { speak, stopSpeech } from "../../../../lib/tts";
import type { BankExercise, SpokenSummary, SpokenTurn } from "../../../../lib/practiceBank";
import { SpeechToTextField } from "../../../chat/assessment/shared/ui/SpeechToTextField";
import { StickyExerciseBar } from "../../../chat/assessment/shared/ui/StickyExerciseBar";
import { AlertModal } from "../../../common/AlertModal";
import { renderBold } from "../../../chat/assessment/utils/markdown";
import type { LLMHistoryEntry } from "../../../../types";

/**
 * Pausa, em ms, entre duas falas da conversa modelo. Dá ao aluno o tempo de
 * perceber que a fala mudou de pessoa antes de a seguinte começar.
 */
const MODEL_LINE_GAP_MS = 600;

/** Props do `SpokenRoleplayItem`. */
interface SpokenRoleplayItemProps {
  /** O exercício, com a situação, os papéis e as fases da conversa. */
  exercise: BankExercise;
  /** Variante do inglês da conta. */
  variant: "UK" | "US";
  /** Avança para o exercício seguinte. */
  onNext?: () => void;
  /** Recua para o exercício anterior. */
  onBack?: () => void;
  /** O resumo do servidor chegou: a parte oral acabou. */
  onFinished?: () => void;
  /** Turno e fecho por outro caminho que não o banco (lição com guião). */
  requests?: {
    /** Manda a fala do aluno e devolve a resposta do bot para a fase indicada. */
    turn: (phase: number, transcript: string, history: LLMHistoryEntry[]) => Promise<SpokenTurn>;
    /** Fecha a parte oral com todas as transcrições e devolve o resumo. */
    finish: (transcripts: Record<string, string>) => Promise<SpokenSummary>;
  };
  /** Botões do fim no lugar de "Voltar", "Repetir" e "Próximo exercício". */
  finalActions?: React.ReactNode;
  /** Resumo já feito (a lição foi retomada depois da parte oral). */
  initialSummary?: SpokenSummary | null;
  /**
   * Step da lição a que esta parte oral pertence ("speaking", …). Vazio no
   * Practice, e é isso que separa as duas origens: o modal de um step mostra
   * só as gravações desse step, e nada das lições vai parar ao Practice.
   */
  step?: string;
}

/**
 * Desenha a situação e os papéis e conduz a conversa fase a fase: o aluno
 * grava a sua fala, o bot responde, e no fim chega o resumo.
 */
export const SpokenRoleplayItem: React.FC<SpokenRoleplayItemProps> = ({
  exercise,
  variant,
  onNext,
  onBack,
  onFinished,
  requests,
  finalActions,
  initialSummary = null,
  step = "",
}) => {
  const { t } = useTranslation();
  const authFetch = useAuthFetch();
  const { content } = exercise;
  const phases = content.phases ?? [];
  const targets = content.targets ?? [];

  const [lines, setLines] = useState<LLMHistoryEntry[]>([]);
  const [phase, setPhase] = useState(1);
  const [transcripts, setTranscripts] = useState<Record<number, string>>({});
  const [summary, setSummary] = useState<SpokenSummary | null>(initialSummary);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  /** O aluno parou o modelo a meio: o ciclo das falas desiste na fala seguinte. */
  const modelStoppedRef = useRef(false);
  const linesRef = useRef<LLMHistoryEntry[]>([]);
  /** Gravações guardadas nesta parte oral, pela ordem das fases. */
  const recordingIdsRef = useRef<number[]>([]);
  /** Gravações a caminho do servidor, esperadas antes do fecho. */
  const pendingSavesRef = useRef<Promise<void>[]>([]);

  const currentPhase = phases.find((entry) => entry.number === phase) ?? null;
  const done = summary !== null;

  /**
   * Lê a conversa modelo em voz alta, fala a fala, com a voz do bot da
   * variante.
   *
   * Lida devagar (`slow`), e com uma pausa entre falas. À velocidade normal e
   * seguidas, as falas saíam por cima umas das outras e o aluno não chegava a
   * distinguir quem dizia o quê — e o ponto do modelo é precisamente poder
   * acompanhá-lo e repeti-lo. É uma conversa para imitar, não uma gravação
   * para ouvir de corrida.
   */
  const playModel = async () => {
    if (speaking) {
      modelStoppedRef.current = true;
      stopSpeech();
      setSpeaking(false);
      return;
    }
    modelStoppedRef.current = false;
    setSpeaking(true);
    const voiceId = BOT_VOICES[variant][0].id;
    for (const line of content.model ?? []) {
      if (modelStoppedRef.current) break;
      await new Promise<void>((resolve) => {
        void speak(line.text, { voiceId, slow: true, authFetch, onEnd: resolve });
      });
      if (modelStoppedRef.current) break;
      await new Promise<void>((resolve) => {
        window.setTimeout(resolve, MODEL_LINE_GAP_MS);
      });
    }
    setSpeaking(false);
  };

  /** Guarda a gravação da fase em "As minhas gravações"; falhar aqui não trava a conversa. */
  const saveRecording = useCallback(
    async (audio: Blob, extension: string, seconds: number) => {
      try {
        const body = new FormData();
        body.append("audio", audio, `recording.${extension}`);
        body.append("unit_id", exercise.unit_code);
        body.append("variant", variant);
        body.append("recording_type", "speaking");
        // A duração medida no browser. Sem ela o servidor guarda 0 e a tabela
        // das gravações mostra 0:00 em todas as da parte oral.
        body.append("duration", String(seconds));
        body.append("step", step);
        // De que exercício é a gravação: é por aqui que o tecto é contado, e
        // é o que impede a segunda conversa de uma unidade de despejar as
        // gravações da primeira.
        body.append("exercise_key", step ? `${step}:${exercise.unit_code}` : `bank:${exercise.id}`);
        const res = await authFetch("/api/recordings/save/", { method: "POST", body });
        if (!res.ok) return;
        const saved = (await res.json()) as { id?: number };
        if (saved.id) recordingIdsRef.current = [...recordingIdsRef.current, saved.id];
      } catch {
        // Sem gravação guardada, a parte oral segue; o resumo fica sem o
        // veredicto de inteligibilidade.
      }
    },
    [authFetch, exercise.id, exercise.unit_code, step, variant],
  );

  /**
   * Lança a gravação e fica com a promessa, para o fecho não a ultrapassar.
   *
   * Guarda em "As minhas gravações" venha o exercício do Practice ou de uma
   * lição com guião. Numa lição a pronúncia não é avaliada: a gravação é só
   * para o aluno se ouvir.
   */
  const trackRecording = useCallback(
    (audio: Blob, extension: string, seconds: number) => {
      pendingSavesRef.current = [...pendingSavesRef.current, saveRecording(audio, extension, seconds)];
    },
    [saveRecording],
  );

  /** Envia a transcrição da fase, mostra a fala do bot e avança de fase. */
  const sendTurn = useCallback(
    async (transcript: string) => {
      setBusy(true);
      const history = linesRef.current;
      try {
        let turn: SpokenTurn;
        if (requests) {
          turn = await requests.turn(phase, transcript, history);
        } else {
          const res = await authFetch("/api/practice/speaking/turn/", {
            method: "POST",
            json: { exercise_id: exercise.id, variant, phase, transcript, history },
          });
          if (!res.ok) throw new Error(String(res.status));
          turn = (await res.json()) as SpokenTurn;
        }
        const said: Record<number, string> = { ...transcripts, [phase]: transcript };
        setTranscripts(said);
        linesRef.current = [...history, { role: "user", content: transcript }, { role: "assistant", content: turn.reply }];
        setLines(linesRef.current);

        if (turn.next_phase !== null) {
          setPhase(turn.next_phase);
          return;
        }
        // O upload do áudio é mais lento do que o turno: sem esperar, os
        // recording_ids da última fase (ou de todas) chegariam vazios e o
        // servidor ficava sem base para o veredicto de inteligibilidade.
        await Promise.allSettled(pendingSavesRef.current);
        const byPhase = Object.fromEntries(Object.entries(said).map(([number, text]) => [String(number), text]));
        if (requests) {
          setSummary(await requests.finish(byPhase));
        } else {
          const finish = await authFetch("/api/practice/speaking/finish/", {
            method: "POST",
            json: {
              exercise_id: exercise.id,
              variant,
              transcripts: byPhase,
              recording_ids: recordingIdsRef.current,
              attempt: "first",
            },
          });
          if (!finish.ok) throw new Error(String(finish.status));
          setSummary((await finish.json()) as SpokenSummary);
        }
        onFinished?.();
      } catch {
        setFailed(true);
      } finally {
        setBusy(false);
      }
    },
    [authFetch, exercise.id, onFinished, phase, requests, transcripts, variant],
  );

  /** Começa a parte oral outra vez, do zero (a 1.ª tentativa é a que ficou registada). */
  const restart = () => {
    stopSpeech();
    linesRef.current = [];
    recordingIdsRef.current = [];
    pendingSavesRef.current = [];
    setLines([]);
    setPhase(1);
    setTranscripts({});
    setSummary(null);
  };

  return (
    <div className="space-y-4">
      <div className="rounded-2xl border border-white/10 bg-black/20 p-4" lang="en">
        <p className="mb-2 text-xs font-black uppercase tracking-widest text-white/80">{t("practiceSituation")}</p>
        <p className="text-base leading-relaxed text-white">{renderBold(content.situation ?? "")}</p>
        <dl className="mt-3 grid gap-2 sm:grid-cols-2">
          <div className="rounded-xl border border-white/10 bg-white/5 p-3">
            <dt className="text-xs font-black uppercase tracking-widest text-indigo-200">AngloBot</dt>
            <dd className="text-sm text-white/90">{renderBold(content.role_bot ?? "")}</dd>
          </div>
          <div className="rounded-xl border border-white/10 bg-white/5 p-3">
            <dt className="text-xs font-black uppercase tracking-widest text-indigo-200">{t("practiceYourRole")}</dt>
            <dd className="text-sm text-white/90">{renderBold(content.role_student ?? "")}</dd>
          </div>
        </dl>
      </div>

      <StickyExerciseBar>
        <div className="rounded-2xl border border-white/10 bg-black/20 p-3">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs font-black uppercase tracking-widest text-white/80">{t("practiceTargetPhrases")}</p>
            <button
              type="button"
              onClick={() => void playModel()}
              className="flex min-h-11 items-center gap-2 rounded-xl border border-white/40 bg-white/5 px-3 text-xs font-bold uppercase tracking-widest text-white hover:bg-white/10"
            >
              {speaking ? <Square size={14} aria-hidden="true" /> : <Play size={14} aria-hidden="true" />}
              {speaking ? t("practiceStopModel") : t("practicePlayModel")}
            </button>
          </div>
          <div className="flex flex-wrap gap-2" lang="en">
            {targets.map((phrase) => {
              const said = summary?.said.includes(phrase);
              return (
                <span
                  key={phrase}
                  className={`inline-flex min-h-11 items-center gap-1.5 rounded-lg border px-3 text-base ${
                    said ? "border-emerald-300 bg-emerald-800 text-white" : "border-white/40 bg-white/5 text-white"
                  }`}
                >
                  {said && <Check size={14} aria-hidden="true" />}
                  {phrase}
                </span>
              );
            })}
          </div>
        </div>
      </StickyExerciseBar>

      <div className="space-y-3">
        {lines.map((line, index) => (
          <div key={index} className={`flex gap-3 ${line.role === "user" ? "flex-row-reverse" : ""}`}>
            <span className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-white/20 bg-white/10 text-xs font-black text-indigo-200">
              {line.role === "user" ? t("practiceMeShort") : "AB"}
            </span>
            <div
              className={`max-w-[85%] rounded-2xl border px-4 py-3 ${
                line.role === "user"
                  ? "rounded-tr-sm border-indigo-300/40 bg-indigo-500/20"
                  : "rounded-tl-sm border-white/15 bg-white/10"
              }`}
            >
              <p lang="en" className="text-base leading-relaxed text-white">{line.content}</p>
            </div>
          </div>
        ))}
        {busy && (
          <p className="text-sm font-bold text-white/80" aria-live="polite">
            <Loader2 size={14} className="mr-2 inline animate-spin" aria-hidden="true" />
            {t("practiceSpeakingWait")}
          </p>
        )}
      </div>

      {!done && currentPhase && (
        <div className="rounded-2xl border border-white/10 bg-black/20 p-4">
          <p className="mb-3 text-sm font-bold text-white/90">
            <span className="text-indigo-200">
              {t("practicePhase").replace("{number}", String(currentPhase.number)).replace("{total}", String(phases.length))}:{" "}
            </span>
            <span lang="en">{renderBold(currentPhase.task)}</span>
          </p>
          <SpeechToTextField
            value={transcripts[currentPhase.number] ?? ""}
            onChange={() => {}}
            onTranscriptReady={(transcript) => void sendTurn(transcript)}
            onRecorded={trackRecording}
            sessionId={null}
            questionKey={`practice-spoken-${exercise.id}-${currentPhase.number}`}
            endpoint="/api/chat/transcribe/"
            disabled={busy}
          />
        </div>
      )}

      {summary && (
        <div className="rounded-2xl border border-emerald-300/30 bg-emerald-500/10 p-4">
          <p className="mb-2 text-xs font-black uppercase tracking-widest text-emerald-200">{t("practiceSummary")}</p>
          <p className="text-base font-black text-white">
            {t("practicePhrasesSaid")
              .replace("{said}", String(summary.said.length))
              .replace("{total}", String(targets.length))}
          </p>
          <ul className="mt-2 space-y-1 text-sm text-white/90">
            <li>
              {t("practicePhasesDone")
                .replace("{done}", String(summary.phases_done))
                .replace("{total}", String(summary.phases_total))}
            </li>
            {summary.missing.length > 0 && (
              <li className="text-white/80">
                {t("practicePhrasesMissing")}: <span lang="en">{summary.missing.join(", ")}</span>
              </li>
            )}
            {summary.clear === false && <li className="text-amber-200">{t("practiceNotClear")}</li>}
          </ul>
        </div>
      )}

      {finalActions ? (
        done && <div className="flex flex-wrap justify-end gap-2 border-t border-white/10 pt-4">{finalActions}</div>
      ) : (
      <div className="flex flex-wrap gap-2 border-t border-white/10 pt-4">
        <button type="button" onClick={() => onBack?.()} className="min-h-11 rounded-xl border border-white/40 bg-white/5 px-6 text-xs font-bold uppercase tracking-widest text-white hover:bg-white/10">
          {t("practiceBack")}
        </button>
        {done && (
          <>
            <button type="button" onClick={restart} className="flex min-h-11 items-center gap-2 rounded-xl border border-white/40 bg-white/5 px-6 text-xs font-bold uppercase tracking-widest text-white hover:bg-white/10">
              <RotateCcw size={16} aria-hidden="true" />
              {t("practiceRepeatSpoken")}
            </button>
            <button type="button" onClick={() => onNext?.()} className="min-h-11 rounded-xl bg-indigo-700 px-6 text-xs font-bold uppercase tracking-widest text-white hover:bg-indigo-800">
              {t("practiceNextExercise")}
            </button>
          </>
        )}
      </div>
      )}

      <AlertModal
        isOpen={failed}
        onClose={() => setFailed(false)}
        title={t("practiceErrorTitle")}
        body={t("practiceSpeakingFailed")}
      />
    </div>
  );
};
