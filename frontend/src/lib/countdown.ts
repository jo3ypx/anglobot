/**
 * src/lib/countdown.ts
 *
 * Formatação da contagem decrescente até à próxima tentativa de uma
 * avaliação.
 */

/** Milissegundos num segundo. */
const MS_PER_SECOND = 1000;
/** Milissegundos num minuto. */
const MS_PER_MINUTE = 60 * MS_PER_SECOND;
/** Milissegundos numa hora. */
const MS_PER_HOUR = 60 * MS_PER_MINUTE;
/** Milissegundos num dia. */
const MS_PER_DAY = 24 * MS_PER_HOUR;

/**
 * Formata um intervalo positivo em milissegundos: "2d 3h 15m" com pelo
 * menos um dia, "3h 15m" com pelo menos uma hora, e "15m 30s" abaixo disso.
 */
export function formatCountdown(diffMs: number): string {
  const days = Math.floor(diffMs / MS_PER_DAY);
  const hours = Math.floor((diffMs % MS_PER_DAY) / MS_PER_HOUR);
  const mins = Math.floor((diffMs % MS_PER_HOUR) / MS_PER_MINUTE);
  const secs = Math.floor((diffMs % MS_PER_MINUTE) / MS_PER_SECOND);
  return days > 0
    ? `${days}d ${hours}h ${mins}m`
    : hours > 0
      ? `${hours}h ${mins}m`
      : `${mins}m ${secs}s`;
}
