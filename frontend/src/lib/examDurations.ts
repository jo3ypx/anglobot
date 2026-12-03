/**
 * src/lib/examDurations.ts
 *
 * Duração de cada módulo do exame de nível, por nível, e ordem dos
 * módulos. Usado pelo fluxo do exame e pelo modal "Before You Begin"
 * (FinalExamCard.tsx), que mostra a duração total.
 *
 * IMPORTANTE: esta tabela TEM de ficar idêntica a MODULE_DURATIONS em
 * api/selectors/exam/exam.py (usada por exam_state_get, exam_start e
 * GET /api/exam/module-info/). Qualquer alteração aqui exige a alteração
 * espelhada no backend.
 */

/**
 * Do B1 ao C2 os valores são os tempos publicados pela Cambridge para o exame
 * correspondente (Preliminary, First, Advanced e Proficiency), minuto a minuto
 * — incluindo Reading e Writing como módulos separados, que é a estrutura do
 * B1 Preliminary.
 *
 * Dois níveis fogem a isso:
 * - A2: o A2 Key tem Reading e Writing num papel único de 60 min; aqui são dois
 *   módulos, 40 + 30, dez minutos acima do total oficial;
 * - A1: não há qualificação da Cambridge neste nível. O Listening é
 *   dimensionado pelo áudio real dos 4 exercícios com plays_allowed=2, mais o
 *   tempo de resposta de cada item (≈30 min).
 *
 * A mesma nota está em api/selectors/exam/exam.py.
 */
export const MODULE_DURATIONS: Record<string, Record<string, number>> = {
  listening: { A1: 30, A2: 30, B1: 30, B2: 40, C1: 40, C2: 40 },
  reading_use_of_english: { A1: 30, A2: 40, B1: 45, B2: 75, C1: 90, C2: 90 },
  writing: { A1: 20, A2: 30, B1: 45, B2: 80, C1: 90, C2: 90 },
  // Speaking com as 3 partes (Interview, Long Turn e Collaborative Task em
  // B1–C2; Interview e Picture Discussion em A1/A2, ver
  // api/services/ai/engines/speaking_scoring.py). B2, C1 e C2 são os tempos
  // publicados pela Cambridge; A2 e B1 o topo dos intervalos publicados (8-10 e
  // 10-12). O tempo oficial é por par de candidatos, e aqui há um candidato só.
  speaking: { A1: 10, A2: 10, B1: 12, B2: 14, C1: 15, C2: 16 },
};

// Ordem dos módulos do exame.
export const MODULE_ORDER = [
  "listening",
  "reading_use_of_english",
  "writing",
  "speaking",
];

/**
 * Duração do módulo nesse nível, em minutos. Um módulo ou nível fora das
 * tabelas acima dá 40 minutos, para o exame nunca arrancar sem tempo.
 */
export function getModuleDuration(module: string, level: string): number {
  return MODULE_DURATIONS[module]?.[level] ?? 40;
}

/** Soma a duração de todos os módulos do exame para um nível — usada no
 * badge "Estimated duration: Xh Ym" do modal "Before You Begin". */
export function getTotalExamDuration(level: string): number {
  return MODULE_ORDER.reduce(
    (total, mod) => total + getModuleDuration(mod, level),
    0,
  );
}

/**
 * Formata minutos totais como "Xh Ym" — sem "0h" quando for só minutos,
 * sem til "~" (a duração é a soma exacta das tabelas acima, não uma
 * estimativa arredondada).
 */
export function formatExamDuration(totalMinutes: number): string {
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  if (hours === 0) return `${minutes}m`;
  if (minutes === 0) return `${hours}h`;
  return `${hours}h ${minutes}m`;
}
