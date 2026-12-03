/**
 * src/lib/timeRemainingLabel.ts
 *
 * O texto acessível dos temporizadores do PC e do exame: "Tempo
 * restante: 4 min" — em minutos inteiros, e em segundos no último minuto. Os
 * algarismos que mudam a cada segundo ficam escondidos do leitor de ecrã, e
 * este texto não é região viva: o leitor lê-o quando lá chega, sem ser
 * interrompido a cada segundo.
 */

/**
 * Constrói a frase a partir dos segundos que faltam.
 *
 * Negativos e fracções são cortados primeiro. Abaixo de um minuto conta
 * segundos; acima, arredonda os minutos para cima, para o texto nunca dizer
 * menos tempo do que o que resta de facto.
 */
export function timeRemainingLabel(seconds: number, t: (key: string) => string): string {
  const safe = Math.max(0, Math.floor(seconds));
  if (safe < 60) return t("timeLeftSeconds").replace("{n}", String(safe));
  return t("timeLeftMinutes").replace("{n}", String(Math.ceil(safe / 60)));
}
