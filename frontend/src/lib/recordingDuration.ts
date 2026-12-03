/**
 * src/lib/recordingDuration.ts
 *
 * A duração de uma gravação do aluno escrita como "m:ss", usada nos dois
 * sítios onde as gravações aparecem: o bloco de gravação da lição
 * (components/chat/lesson/script/RecordingBlock.tsx) e a tabela das gravações
 * guardadas (components/common/reference/RecordingsModal.tsx).
 *
 * Não confundir com lib/timeRemainingLabel.ts, que escreve o tempo que falta
 * num temporizador, nem com lib/countdown.ts, que escreve o intervalo até à
 * próxima tentativa de uma avaliação.
 */

/**
 * Formata segundos como "m:ss", com os segundos sempre a dois algarismos.
 *
 * @param totalSeconds Duração em segundos. Valores negativos, não finitos ou
 *   zero dão "0:00"; as fracções de segundo são cortadas.
 */
export function formatDuration(totalSeconds: number): string {
  const safe = Number.isFinite(totalSeconds) && totalSeconds > 0 ? totalSeconds : 0;
  return `${Math.floor(safe / 60)}:${String(Math.floor(safe % 60)).padStart(2, "0")}`;
}
