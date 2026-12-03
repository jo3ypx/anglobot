// src/components/chat/assessment/shared/ui/ExerciseTimer.tsx
//
// Temporizador de um exercício de Speaking, com os tempos do guião oficial da
// Cambridge. Mostra a contagem decrescente e "Time's up" no fim; ao chegar a 0
// chama onExpire uma única vez, para o exercício bloquear a gravação. O limite
// duro do módulo é o temporizador do cabeçalho.
//
// resetKey reinicia a contagem quando se muda de secção dentro do mesmo
// exercício (ex.: cartão → discussão).

import { useState, useRef, useEffect } from "react";
import { Clock } from "lucide-react";
import { useTranslation } from "../../../../../hooks/i18n/useTranslation";
import { timeRemainingLabel } from "../../../../../lib/timeRemainingLabel";

/**
 * Desenha a contagem decrescente em "m:ss" e, no fim, o aviso de tempo
 * esgotado. A contagem recomeça sempre que `durationSeconds` ou `resetKey`
 * mudam.
 */
export const ExerciseTimer: React.FC<{
  /** Duração da contagem, em segundos. */
  durationSeconds: number;
  /** Mudar este valor reinicia a contagem (troca de secção do exercício). */
  resetKey?: string | number;
  /** Chamado uma única vez quando a contagem chega a 0. */
  onExpire?: () => void;
}> = ({ durationSeconds, resetKey, onExpire }) => {
  const { t } = useTranslation();
  /** Segundos que faltam. */
  const [remaining, setRemaining] = useState(durationSeconds);
  /** Já se chamou `onExpire` nesta contagem. */
  const hasExpiredRef = useRef(false);
  // Callback mais recente, lido pelo intervalo sem o reiniciar.
  const onExpireRef = useRef(onExpire);
  useEffect(() => {
    onExpireRef.current = onExpire;
  }, [onExpire]);

  useEffect(() => {
    // Reinicia a contagem quando muda a duração ou a secção.
    const run = () => {
      setRemaining(durationSeconds);
      hasExpiredRef.current = false;
    };
    run();
  }, [durationSeconds, resetKey]);

  useEffect(() => {
    const id = setInterval(() => {
      setRemaining((r) => {
        if (r <= 1) {
          if (!hasExpiredRef.current) {
            hasExpiredRef.current = true;
            // setTimeout 0 — nunca chamar o callback do pai a meio de um
            // setState do próprio timer (evita "Cannot update a
            // component while rendering a different component").
            setTimeout(() => onExpireRef.current?.(), 0);
          }
          return 0;
        }
        return r - 1;
      });
    }, 1000);
    return () => clearInterval(id);
  }, [durationSeconds, resetKey]);

  const minutes = Math.floor(remaining / 60);
  const seconds = remaining % 60;
  const isDone = remaining === 0;
  const isLow = !isDone && remaining <= Math.max(15, durationSeconds * 0.2);

  return (
    <div
      className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-xl border text-xs font-black tabular-nums transition-colors ${
        isDone
          ? "bg-red-500/10 border-red-500/30 text-red-200"
          : isLow
            ? "bg-red-500/10 border-red-500/30 text-red-200 animate-pulse"
            : "bg-white/5 border-white/10 text-white/80"
      }`}
    >
      <Clock size={12} aria-hidden="true" />
      {isDone ? (
        t("exerciseTimeUp")
      ) : (
        <>
          <span aria-hidden="true">{`${minutes}:${seconds.toString().padStart(2, "0")}`}</span>
          <span className="sr-only">{timeRemainingLabel(remaining, t)}</span>
        </>
      )}
    </div>
  );
};
