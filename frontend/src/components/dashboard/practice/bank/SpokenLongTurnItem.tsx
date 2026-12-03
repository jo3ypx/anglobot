/**
 * src/components/dashboard/practice/bank/SpokenLongTurnItem.tsx
 *
 * Long turn falado do banco do Practice (exercise_type "spoken_long_turn", o
 * formato do exame de Proficiency): o cartão com a pergunta e as ideias
 * (SpidergramCard, o mesmo do collaborative task do exame), o long turn do
 * aluno com um relógio que só guia, e a discussão com o bot por fases.
 *
 * Divisão de trabalho, como na parte oral dos roleplays
 * (SpokenRoleplayItem): a fala do bot vem de POST /api/practice/speaking/turn/
 * e o resumo do fim de POST /api/practice/speaking/finish/, contado pelo
 * código (tempo falado, ideias do cartão referidas, fases, inteligibilidade).
 * O componente não avalia nada.
 *
 * O relógio conta o tempo das gravações da fase 1 (o SpeechToTextField avisa
 * quando a gravação começa e acaba) e não bloqueia: dois minutos é o que o
 * exame pede, não um limite. Esse tempo vai no fecho (`seconds`). Cada
 * gravação é guardada em "As minhas gravações", e a resposta possível do livro
 * só chega no resumo.
 */
import React, { useCallback, useEffect, useRef, useState } from "react";
import { Loader2, RotateCcw } from "lucide-react";
import { useAuthFetch } from "../../../../hooks/auth/useAuthFetch";
import { useTranslation } from "../../../../hooks/i18n/useTranslation";
import { formatSeconds, type BankExercise, type LongTurnSummary, type SpokenTurn } from "../../../../lib/practiceBank";
import { SpeechToTextField } from "../../../chat/assessment/shared/ui/SpeechToTextField";
import { SpidergramCard } from "../../../chat/assessment/shared/ui/SpidergramCard";
import { AlertModal } from "../../../common/AlertModal";
import { renderBold } from "../../../chat/assessment/utils/markdown";
import type { LLMHistoryEntry } from "../../../../types";

/** Props do `SpokenLongTurnItem`. */
interface SpokenLongTurnItemProps {
  /** O exercício, com o cartão de tópicos e o tempo de fala alvo. */
  exercise: BankExercise;
  /** Variante do inglês da conta. */
  variant: "UK" | "US";
  /** Avança para o exercício seguinte. Sem efeito com `finalActions`. */
  onNext?: () => void;
  /** Recua para o exercício anterior. Mesma nota do `onNext`. */
  onBack?: () => void;
  /** O resumo do servidor chegou: o exercício acabou. */
  onFinished?: () => void;
  /**
   * Botões do rodapé depois do resumo, em vez dos de navegação: quem monta o
   * bloco é que decide se há para onde ir (numa lição com guião, "Continuar";
   * na aula do Practice, nada, porque a aula acaba por baixo da conversa).
   */
  finalActions?: React.ReactNode;
}

/**
 * Desenha o cartão de tópicos, o relógio-guia do tempo de fala e o campo de
 * gravação. No fim pede o resumo ao servidor e mostra-o.
 */
export const SpokenLongTurnItem: React.FC<SpokenLongTurnItemProps> = ({ exercise, variant, onNext, onBack, onFinished, finalActions }) => {
  const { t } = useTranslation();
  const authFetch = useAuthFetch();
  const { content } = exercise;
  /** Fases do exercício; vazio quando o exercício tem uma só. */
  const phases = content.phases ?? [];
  /** Segundos de fala que se pedem ao aluno. */
  const target = content.speaking_seconds ?? 120;

  const [lines, setLines] = useState<LLMHistoryEntry[]>([]);
  const [phase, setPhase] = useState(1);
  const [transcripts, setTranscripts] = useState<Record<number, string>>({});
  const [summary, setSummary] = useState<LongTurnSummary | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  /** Segundos já gravados no long turn (fase 1) e o início da gravação em curso. */
  const [spoken, setSpoken] = useState(0);
  const [recordingSince, setRecordingSince] = useState<number | null>(null);
  const [now, setNow] = useState(() => Date.now());
  const linesRef = useRef<LLMHistoryEntry[]>([]);
  const spokenRef = useRef(0);
  const recordingSinceRef = useRef<number | null>(null);
  const recordingIdsRef = useRef<number[]>([]);
  const pendingSavesRef = useRef<Promise<void>[]>([]);

  const currentPhase = phases.find((entry) => entry.number === phase) ?? null;
  const done = summary !== null;

  // O relógio só anda durante a gravação do long turn.
  useEffect(() => {
    if (recordingSince === null) return;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [recordingSince]);

  const onRecordingChange = useCallback(
    (recording: boolean) => {
      if (phase !== 1) return;
      if (recording) {
        const start = Date.now();
        recordingSinceRef.current = start;
        setNow(start);
        setRecordingSince(start);
        return;
      }
      // A soma fica fora de qualquer função de actualização de estado, que o
      // StrictMode corre duas vezes.
      const since = recordingSinceRef.current;
      recordingSinceRef.current = null;
      if (since !== null) {
        spokenRef.current += (Date.now() - since) / 1000;
        setSpoken(spokenRef.current);
      }
      setRecordingSince(null);
    },
    [phase],
  );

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
        const res = await authFetch("/api/recordings/save/", { method: "POST", body });
        if (!res.ok) return;
        const saved = (await res.json()) as { id?: number };
        if (saved.id) recordingIdsRef.current = [...recordingIdsRef.current, saved.id];
      } catch {
        // Sem gravação guardada, o exercício segue; o resumo fica sem o
        // veredicto de inteligibilidade.
      }
    },
    [authFetch, exercise.unit_code, variant],
  );

  const trackRecording = useCallback(
    (audio: Blob, extension: string, seconds: number) => {
      pendingSavesRef.current = [...pendingSavesRef.current, saveRecording(audio, extension, seconds)];
    },
    [saveRecording],
  );

  /** Envia a transcrição da fase, mostra a fala do bot e avança; na última, fecha. */
  const sendTurn = useCallback(
    async (transcript: string) => {
      setBusy(true);
      const history = linesRef.current;
      try {
        const res = await authFetch("/api/practice/speaking/turn/", {
          method: "POST",
          json: { exercise_id: exercise.id, variant, phase, transcript, history },
        });
        if (!res.ok) throw new Error(String(res.status));
        const turn = (await res.json()) as SpokenTurn;
        const said: Record<number, string> = { ...transcripts, [phase]: transcript };
        setTranscripts(said);
        linesRef.current = [...history, { role: "user", content: transcript }, { role: "assistant", content: turn.reply }];
        setLines(linesRef.current);
        if (turn.next_phase !== null) {
          setPhase(turn.next_phase);
          return;
        }
        await Promise.allSettled(pendingSavesRef.current);
        const finish = await authFetch("/api/practice/speaking/finish/", {
          method: "POST",
          json: {
            exercise_id: exercise.id,
            variant,
            transcripts: Object.fromEntries(Object.entries(said).map(([number, text]) => [String(number), text])),
            recording_ids: recordingIdsRef.current,
            attempt: "first",
            seconds: spokenRef.current > 0 ? Math.round(spokenRef.current) : null,
          },
        });
        if (!finish.ok) throw new Error(String(finish.status));
        setSummary((await finish.json()) as LongTurnSummary);
        onFinished?.();
      } catch {
        setFailed(true);
      } finally {
        setBusy(false);
      }
    },
    [authFetch, exercise.id, onFinished, phase, transcripts, variant],
  );

  const restart = () => {
    linesRef.current = [];
    recordingIdsRef.current = [];
    pendingSavesRef.current = [];
    spokenRef.current = 0;
    recordingSinceRef.current = null;
    setSpoken(0);
    setRecordingSince(null);
    setLines([]);
    setPhase(1);
    setTranscripts({});
    setSummary(null);
  };

  const elapsed = spoken + (recordingSince !== null ? (now - recordingSince) / 1000 : 0);

  return (
    <div className="space-y-4">
      <section className="rounded-2xl border border-white/10 bg-black/20 p-4" aria-labelledby={`long-turn-card-${exercise.id}`}>
        <h3 id={`long-turn-card-${exercise.id}`} className="mb-2 text-xs font-black uppercase tracking-widest text-white/80">
          {t("practiceLongTurnCard")}
        </h3>
        <div lang="en">
          {/* O SVG não é lido pelos leitores de ecrã: o cartão vai também em texto. */}
          <div aria-hidden="true">
            <SpidergramCard title={content.card?.title ?? ""} bullets={content.card?.bullets ?? []} />
          </div>
          <div className="sr-only">
            <p>{content.card?.title}</p>
            <ul>
              {(content.card?.bullets ?? []).map((bullet) => (
                <li key={bullet}>{bullet}</li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <div className="space-y-3">
        {lines.map((line, index) => (
          <div key={index} className={`flex gap-3 ${line.role === "user" ? "flex-row-reverse" : ""}`}>
            <span className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-white/20 bg-white/10 text-xs font-black text-indigo-200">
              {line.role === "user" ? t("practiceMeShort") : "AB"}
            </span>
            <div
              className={`max-w-[85%] rounded-2xl border px-4 py-3 ${
                line.role === "user" ? "rounded-tr-sm border-indigo-300/40 bg-indigo-500/20" : "rounded-tl-sm border-white/15 bg-white/10"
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
          {currentPhase.number === 1 && (
            <div className="mb-3 space-y-1">
              <p className="text-sm text-white/80">{t("practiceLongTurnGuide").replace("{target}", formatSeconds(target))}</p>
              {/* O relógio muda a cada segundo: fica fora do aria-live, para não interromper. */}
              <p className={`font-mono text-lg font-black ${elapsed > target ? "text-amber-200" : "text-white"}`}>
                {t("practiceLongTurnElapsed").replace("{elapsed}", formatSeconds(elapsed)).replace("{target}", formatSeconds(target))}
              </p>
            </div>
          )}
          <SpeechToTextField
            value={transcripts[currentPhase.number] ?? ""}
            onChange={() => {}}
            onTranscriptReady={(transcript) => void sendTurn(transcript)}
            onRecorded={trackRecording}
            onRecordingChange={onRecordingChange}
            sessionId={null}
            questionKey={`practice-long-turn-${exercise.id}-${currentPhase.number}`}
            endpoint="/api/chat/transcribe/"
            disabled={busy}
          />
        </div>
      )}

      {summary && (
        <div className="space-y-3 rounded-2xl border border-emerald-300/30 bg-emerald-500/10 p-4">
          <p className="text-xs font-black uppercase tracking-widest text-emerald-200">{t("practiceSummary")}</p>
          <ul className="space-y-1 text-base text-white">
            <li>
              {summary.seconds === null
                ? t("practiceSpokeUnknown")
                : t("practiceSpokeFor").replace("{time}", formatSeconds(summary.seconds)).replace("{target}", formatSeconds(summary.target_seconds))}
            </li>
            <li className="font-black">
              {t("practiceIdeasMentioned")
                .replace("{count}", String(summary.ideas_mentioned.length))
                .replace("{total}", String(summary.ideas_mentioned.length + summary.ideas_missing.length))}
              {summary.ideas_mentioned.length > 0 && (
                <span lang="en" className="font-normal">: {summary.ideas_mentioned.join(", ")}</span>
              )}
            </li>
            {summary.ideas_missing.length > 0 && (
              <li className="text-white/80">
                {t("practiceIdeasMissing")}: <span lang="en">{summary.ideas_missing.join(", ")}</span>
              </li>
            )}
            <li className="text-white/80">
              {t("practicePhasesDone").replace("{done}", String(summary.phases_done)).replace("{total}", String(summary.phases_total))}
            </li>
            {summary.clear === false && <li className="text-amber-200">{t("practiceNotClear")}</li>}
          </ul>
          {summary.possible_answer && summary.possible_answer.length > 0 && (
            <details className="rounded-xl border border-white/10 bg-black/20 p-3">
              <summary className="min-h-11 cursor-pointer py-2 text-sm font-black uppercase tracking-widest text-indigo-200">
                {t("practiceSpokenPossibleAnswer")}
              </summary>
              <dl lang="en" className="mt-2 space-y-3">
                {summary.possible_answer.map((line, index) => (
                  <div key={index} className="grid gap-x-3 sm:grid-cols-[7rem_minmax(0,1fr)]">
                    <dt className="font-black text-indigo-200">{line.speaker}</dt>
                    <dd className="m-0 text-base leading-relaxed text-white/90">{renderBold(line.text)}</dd>
                  </div>
                ))}
              </dl>
            </details>
          )}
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

      <AlertModal isOpen={failed} onClose={() => setFailed(false)} title={t("practiceErrorTitle")} body={t("practiceSpeakingFailed")} />
    </div>
  );
};
