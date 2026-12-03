/**
 * src/i18n/common/exercise_ui.ts
 *
 * Os rótulos das peças de um exercício (o campo da resposta, o botão do
 * áudio, os separadores do texto e da tarefa). As peças estão em
 * components/chat/assessment/shared/ui/ e são as mesmas no exame, no
 * Progress Check e no banco do Practice.
 */
import type { SupportedLanguage } from "../language";

/** Rótulos das peças de um exercício: campo de resposta, botão de áudio e separadores. */
export const exerciseUiTranslations: Record<string, Record<SupportedLanguage, string>> = {
  answerForQuestion: {
    "en-GB": "Answer for question {number}",
    "en-US": "Answer for question {number}",
    "pt-PT": "Resposta à pergunta {number}",
    "pt-BR": "Resposta da pergunta {number}",
    es: "Respuesta a la pregunta {number}",
  },
  answerForQuestionFromWord: {
    "en-GB": "Answer for question {number}, from {word}",
    "en-US": "Answer for question {number}, from {word}",
    "pt-PT": "Resposta à pergunta {number}, a partir de {word}",
    "pt-BR": "Resposta da pergunta {number}, a partir de {word}",
    es: "Respuesta a la pregunta {number}, a partir de {word}",
  },
  audioPlay: {
    "en-GB": "Play",
    "en-US": "Play",
    "pt-PT": "Reproduzir",
    "pt-BR": "Reproduzir",
    es: "Reproducir",
  },
  audioPlayed: {
    "en-GB": "Played",
    "en-US": "Played",
    "pt-PT": "Reproduzido",
    "pt-BR": "Reproduzido",
    es: "Reproducido",
  },
  audioPlaying: {
    "en-GB": "Playing...",
    "en-US": "Playing...",
    "pt-PT": "A tocar...",
    "pt-BR": "Tocando...",
    es: "Reproduciendo...",
  },
  gapNumberLabel: {
    "en-GB": "Gap {number}",
    "en-US": "Gap {number}",
    "pt-PT": "Espaço {number}",
    "pt-BR": "Lacuna {number}",
    es: "Hueco {number}",
  },
  questionsView: {
    "en-GB": "Questions",
    "en-US": "Questions",
    "pt-PT": "Perguntas",
    "pt-BR": "Perguntas",
    es: "Preguntas",
  },
  readingTextView: {
    "en-GB": "Text",
    "en-US": "Text",
    "pt-PT": "Texto",
    "pt-BR": "Texto",
    es: "Texto",
  },
  writingAnswerView: {
    "en-GB": "Your answer",
    "en-US": "Your answer",
    "pt-PT": "A tua resposta",
    "pt-BR": "Sua resposta",
    es: "Tu respuesta",
  },
  writingTaskView: {
    "en-GB": "Task",
    "en-US": "Task",
    "pt-PT": "Tarefa",
    "pt-BR": "Tarefa",
    es: "Tarea",
  },
};
