/**
 * src/i18n/chat/assessment/exam_results.ts
 *
 * Resultado do exame de nível: modal "a calcular" e textos do Statement
 * of Results.
 */
import type { SupportedLanguage } from "../../language";

/** Textos do modal de cálculo e do Statement of Results do exame de nível. */
export const examResultsTranslations: Record<string, Record<SupportedLanguage, string>> = {
  examCalculatingResults: {
    "en-GB": "Calculating your results...",
    "en-US": "Calculating your results...",
    "pt-PT": "A calcular os teus resultados...",
    "pt-BR": "Calculando seus resultados...",
    es: "Calculando tus resultados...",
  },
  examAnalysingExam: {
    "en-GB": "Analysing your exam...",
    "en-US": "Analyzing your exam...",
    "pt-PT": "A analisar o teu exame...",
    "pt-BR": "Analisando seu exame...",
    es: "Analizando tu examen...",
  },
  englishAssessment: {
    "en-GB": "English assessment",
    "en-US": "English assessment",
    "pt-PT": "Avaliação de inglês",
    "pt-BR": "Avaliação de inglês",
    es: "Evaluación de inglés",
  },
  thisIsToCertify: {
    "en-GB": "This is to certify that",
    "en-US": "This is to certify that",
    "pt-PT": "Isto certifica que",
    "pt-BR": "Isto certifica que",
    es: "Esto certifica que",
  },
  thisIsToRecord: {
    "en-GB": "This is a record of the attempt by",
    "en-US": "This is a record of the attempt by",
    "pt-PT": "Isto regista a tentativa de",
    "pt-BR": "Isto registra a tentativa de",
    es: "Esto registra el intento de",
  },
  hasBeenCertifiedAt: {
    "en-GB": "has been certified at",
    "en-US": "has been certified at",
    "pt-PT": "foi certificado(a) no nível",
    "pt-BR": "foi certificado(a) no nível",
    es: "ha sido certificado/a en el nivel",
  },
  didNotReachPrefix: {
    "en-GB": "did not reach",
    "en-US": "did not reach",
    "pt-PT": "não atingiu",
    "pt-BR": "não atingiu",
    es: "no alcanzó",
  },
  butHasBeenCertifiedSuffix: {
    "en-GB": "but has been certified",
    "en-US": "but has been certified",
    "pt-PT": "mas foi certificado(a) no nível",
    "pt-BR": "mas foi certificado(a) no nível",
    es: "pero ha sido certificado/a en el nivel",
  },
  attempted: {
    "en-GB": "attempted",
    "en-US": "attempted",
    "pt-PT": "tentativa",
    "pt-BR": "tentativa",
    es: "intento",
  },
  examAttempted: {
    "en-GB": "exam attempted",
    "en-US": "exam attempted",
    "pt-PT": "exame tentado",
    "pt-BR": "exame tentado",
    es: "examen intentado",
  },
  proficiencyAssessmentCefr: {
    "en-GB": "Proficiency assessment - CEFR aligned",
    "en-US": "Proficiency assessment - CEFR aligned",
    "pt-PT": "Avaliação de proficiência - alinhada com o QECR",
    "pt-BR": "Avaliação de proficiência - alinhada com o QECR",
    es: "Evaluación de competencia - alineada con el MCER",
  },
  overallScore: {
    "en-GB": "Overall score",
    "en-US": "Overall score",
    "pt-PT": "Pontuação geral",
    "pt-BR": "Pontuação geral",
    es: "Puntuación general",
  },
  overallScoreExplanation: {
    "en-GB": "Overall score shown on the adapted Cambridge English Scale, anchored to the",
    "en-US": "Overall score shown on the adapted Cambridge English Scale, anchored to the",
    "pt-PT": "Pontuação geral mostrada na Escala Cambridge adaptada, ancorada no",
    "pt-BR": "Pontuação geral mostrada na Escala Cambridge adaptada, ancorada no",
    es: "Puntuación general mostrada en la Escala Cambridge adaptada, anclada en el",
  },
  examWindowModuleScores: {
    "en-GB": "exam window. Module scores shown as raw percentages",
    "en-US": "exam window. Module scores shown as raw percentages",
    "pt-PT": "exame. As pontuações por módulo são mostradas em percentagem simples",
    "pt-BR": "exame. As pontuações por módulo são mostradas em porcentagem simples",
    es: "examen. Las puntuaciones por módulo se muestran en porcentaje simple",
  },
  promotedTo: {
    "en-GB": "Promoted to",
    "en-US": "Promoted to",
    "pt-PT": "Promovido(a) a",
    "pt-BR": "Promovido(a) a",
    es: "Ascendido/a a",
  },
  highestLevelAchieved: {
    "en-GB": "Highest level achieved - outstanding!",
    "en-US": "Highest level achieved - outstanding!",
    "pt-PT": "Nível mais alto alcançado - excelente!",
    "pt-BR": "Nível mais alto alcançado - excelente!",
    es: "¡Nivel más alto alcanzado - excelente!",
  },
  strongPerformancePrefix: {
    "en-GB": "Your performance was strong enough to certify",
    "en-US": "Your performance was strong enough to certify",
    "pt-PT": "O teu desempenho foi suficientemente forte para certificar o nível",
    "pt-BR": "Seu desempenho foi forte o suficiente para certificar o nível",
    es: "Tu desempeño fue lo suficientemente fuerte para certificar el nivel",
  },
  strongPerformanceSuffix: {
    "en-GB": "just short of the",
    "en-US": "just short of the",
    "pt-PT": "ficando perto do objetivo",
    "pt-BR": "ficando perto do objetivo",
    es: "quedando cerca del objetivo",
  },
  targetSuffix: {
    "en-GB": "target.",
    "en-US": "target.",
    "pt-PT": ".",
    "pt-BR": ".",
    es: ".",
  },
  keepPractisingPrefix: {
    "en-GB": "Keep practising - you can attempt the",
    "en-US": "Keep practicing - you can attempt the",
    "pt-PT": "Continua a praticar - podes tentar o exame de",
    "pt-BR": "Continue praticando - você pode tentar o exame de",
    es: "Sigue practicando - puedes intentar el examen de",
  },
  examAgainSoonSuffix: {
    "en-GB": "exam again soon",
    "en-US": "exam again soon",
    "pt-PT": "novo em breve",
    "pt-BR": "novo em breve",
    es: "nuevo pronto",
  },
  canAttemptAgainOnPrefix: {
    "en-GB": "You can attempt",
    "en-US": "You can attempt",
    "pt-PT": "Podes tentar",
    "pt-BR": "Você pode tentar",
    es: "Puedes intentar",
  },
  againOnSuffix: {
    "en-GB": "again on",
    "en-US": "again on",
    "pt-PT": "de novo a",
    "pt-BR": "de novo em",
    es: "de nuevo el",
  },
  examCandidateFallback: {
    "en-GB": "Candidate",
    "en-US": "Candidate",
    "pt-PT": "Candidato",
    "pt-BR": "Candidato",
    es: "Candidato",
  },
};
