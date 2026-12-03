/**
 * src/lib/studyClock.ts
 *
 * A contagem do relógio de estudo, sem browser nem rede (o hook que a liga aos
 * eventos e ao servidor é hooks/study/useStudyClock.ts). Conta só **tempo
 * confirmado**:
 *
 * - o tempo entre duas interacções (tecla, clique, toque, scroll) conta quando
 *   a segunda chega — ler um texto 4 minutos e depois responder confirma os 4
 *   minutos; sair e não voltar não confirma nada;
 * - uma pausa de mais de MAX_GAP_MS entre interacções não conta, mesmo que o
 *   aluno volte;
 * - enquanto toca um áudio, o tempo conta sozinho (`tickMedia`, de segundo a
 *   segundo);
 * - esconder ou fechar a página confirma o tempo desde a última interacção,
 *   dentro do mesmo limite (`hide`);
 * - com a página escondida nada conta.
 *
 * O servidor soma no máximo o tempo real desde o envio anterior
 * (services/user/study_time.py), por isso dois separadores não contam a dobrar.
 */

/** Pausa máxima entre duas interacções para o intervalo ainda contar. */
export const MAX_GAP_MS = 5 * 60 * 1000;

/**
 * A contagem em si. Guarda o momento da última interacção e os milissegundos
 * já confirmados por enviar; não fala com o browser nem com a rede.
 */
export class StudyClock {
  /** Momento (ms) da última interacção; null quando a contagem está parada. */
  private lastActivity: number | null = null;
  /** Milissegundos já confirmados e ainda por enviar ao servidor. */
  private confirmedMs = 0;

  /** Uma interacção do aluno em `now` (ms). Confirma o intervalo desde a anterior. */
  interact(now: number): void {
    this.confirmSince(now);
    this.lastActivity = now;
  }

  /** Um segundo de áudio a tocar (chamado de segundo a segundo): conta como actividade. */
  tickMedia(now: number): void {
    this.interact(now);
  }

  /** A página ficou escondida ou vai fechar: confirma o tempo desde a última interacção. */
  hide(now: number): void {
    this.confirmSince(now);
    this.lastActivity = null;
  }

  /** Os segundos inteiros confirmados e por enviar; o resto (menos de 1 s) fica para o envio seguinte. */
  take(): number {
    const seconds = Math.floor(this.confirmedMs / 1000);
    this.confirmedMs -= seconds * 1000;
    return seconds;
  }

  /** Um envio falhou: os segundos voltam para o envio seguinte. */
  restore(seconds: number): void {
    this.confirmedMs += seconds * 1000;
  }

  /** Segundos confirmados por enviar (para testes e diagnóstico). */
  pendingSeconds(): number {
    return Math.floor(this.confirmedMs / 1000);
  }

  /**
   * Junta ao tempo confirmado o intervalo desde a última interacção, desde
   * que não passe de `MAX_GAP_MS`; um intervalo maior é tempo parado.
   */
  private confirmSince(now: number): void {
    if (this.lastActivity === null) return;
    const gap = now - this.lastActivity;
    if (gap > 0 && gap <= MAX_GAP_MS) this.confirmedMs += gap;
  }
}
