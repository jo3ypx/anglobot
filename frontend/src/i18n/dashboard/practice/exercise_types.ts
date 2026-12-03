/**
 * src/i18n/dashboard/practice/exercise_types.ts
 *
 * O nome de cada formato de exercício do banco do Practice, como o aluno o vê
 * nas listas das páginas de skill.
 *
 * Diz o que ele vai fazer, não o nome técnico do formato: o aluno não sabe o
 * que é um "gap_word_box". A chave é `exerciseType_<tipo>`, com o tipo tal
 * como o servidor o manda (models/practice/practice_exercise.py:
 * EXERCISE_TYPE_CHOICES), para a tradução se encontrar a partir do dado.
 */
import type { SupportedLanguage } from "../../language";

/** Nome de cada formato, por chave `exerciseType_<tipo>`. */
export const practiceExerciseTypeTranslations: Record<string, Record<SupportedLanguage, string>> = {
  exerciseType_reading_multiple_choice: {
    "en-GB": "Reading with questions",
    "en-US": "Reading with questions",
    "pt-PT": "Leitura com perguntas",
    "pt-BR": "Leitura com perguntas",
    es: "Lectura con preguntas",
  },
  exerciseType_reading_open_response: {
    "en-GB": "Reading with open answers",
    "en-US": "Reading with open answers",
    "pt-PT": "Leitura com respostas abertas",
    "pt-BR": "Leitura com respostas abertas",
    es: "Lectura con respuestas abiertas",
  },
  exerciseType_gap_multiple_choice: {
    "en-GB": "Choose the right option",
    "en-US": "Choose the right option",
    "pt-PT": "Escolher a opção certa",
    "pt-BR": "Escolher a opção certa",
    es: "Elegir la opción correcta",
  },
  exerciseType_gap_word_box: {
    "en-GB": "Complete with words from a box",
    "en-US": "Complete with words from a box",
    "pt-PT": "Completar com palavras de uma caixa",
    "pt-BR": "Completar com palavras de uma caixa",
    es: "Completar con palabras de un recuadro",
  },
  exerciseType_gap_verb_box: {
    "en-GB": "Verbs from a box, in the right form",
    "en-US": "Verbs from a box, in the right form",
    "pt-PT": "Verbos de uma caixa, na forma certa",
    "pt-BR": "Verbos de uma caixa, na forma certa",
    es: "Verbos de un recuadro, en la forma correcta",
  },
  exerciseType_gap_verb_form: {
    "en-GB": "Write the verb in the right form",
    "en-US": "Write the verb in the right form",
    "pt-PT": "Escrever o verbo na forma certa",
    "pt-BR": "Escrever o verbo na forma certa",
    es: "Escribir el verbo en la forma correcta",
  },
  exerciseType_word_order: {
    "en-GB": "Put the words in order",
    "en-US": "Put the words in order",
    "pt-PT": "Ordenar as palavras",
    "pt-BR": "Ordenar as palavras",
    es: "Ordenar las palabras",
  },
  exerciseType_letter_order: {
    "en-GB": "Put the letters in order",
    "en-US": "Put the letters in order",
    "pt-PT": "Ordenar as letras",
    "pt-BR": "Ordenar as letras",
    es: "Ordenar las letras",
  },
  exerciseType_sentence_correction: {
    "en-GB": "Correct the sentence",
    "en-US": "Correct the sentence",
    "pt-PT": "Corrigir a frase",
    "pt-BR": "Corrigir a frase",
    es: "Corregir la frase",
  },
  exerciseType_excerpt_order: {
    "en-GB": "Put the parts in order",
    "en-US": "Put the parts in order",
    "pt-PT": "Ordenar as partes",
    "pt-BR": "Ordenar as partes",
    es: "Ordenar las partes",
  },
  exerciseType_statement_choice: {
    "en-GB": "Decide about each statement",
    "en-US": "Decide about each statement",
    "pt-PT": "Decidir sobre cada afirmação",
    "pt-BR": "Decidir sobre cada afirmação",
    es: "Decidir sobre cada afirmación",
  },
  exerciseType_matching: {
    "en-GB": "Match the pairs",
    "en-US": "Match the pairs",
    "pt-PT": "Fazer corresponder",
    "pt-BR": "Fazer correspondência",
    es: "Relacionar",
  },
  exerciseType_word_insertion: {
    "en-GB": "Add the missing word",
    "en-US": "Add the missing word",
    "pt-PT": "Acrescentar a palavra que falta",
    "pt-BR": "Acrescentar a palavra que falta",
    es: "Añadir la palabra que falta",
  },
  exerciseType_dialogue_multiple_choice: {
    "en-GB": "Complete the conversation",
    "en-US": "Complete the conversation",
    "pt-PT": "Completar a conversa",
    "pt-BR": "Completar a conversa",
    es: "Completar la conversación",
  },
  exerciseType_listening_multiple_choice: {
    "en-GB": "Listen and answer",
    "en-US": "Listen and answer",
    "pt-PT": "Ouvir e responder",
    "pt-BR": "Ouvir e responder",
    es: "Escuchar y responder",
  },
  exerciseType_key_word_transformation: {
    "en-GB": "Rewrite with a key word",
    "en-US": "Rewrite with a key word",
    "pt-PT": "Reescrever com uma palavra dada",
    "pt-BR": "Reescrever com uma palavra dada",
    es: "Reescribir con una palabra dada",
  },
  exerciseType_word_formation: {
    "en-GB": "Form the right word",
    "en-US": "Form the right word",
    "pt-PT": "Formar a palavra certa",
    "pt-BR": "Formar a palavra certa",
    es: "Formar la palabra correcta",
  },
  exerciseType_gapped_sentences: {
    "en-GB": "One word for three sentences",
    "en-US": "One word for three sentences",
    "pt-PT": "Uma palavra para três frases",
    "pt-BR": "Uma palavra para três frases",
    es: "Una palabra para tres frases",
  },
  exerciseType_guided_writing: {
    "en-GB": "Write a short text",
    "en-US": "Write a short text",
    "pt-PT": "Escrever um texto curto",
    "pt-BR": "Escrever um texto curto",
    es: "Escribir un texto corto",
  },
  exerciseType_spoken_roleplay: {
    "en-GB": "Have a conversation out loud",
    "en-US": "Have a conversation out loud",
    "pt-PT": "Conversar em voz alta",
    "pt-BR": "Conversar em voz alta",
    es: "Conversar en voz alta",
  },
  exerciseType_spoken_long_turn: {
    "en-GB": "Speak on a topic",
    "en-US": "Speak on a topic",
    "pt-PT": "Falar sobre um tema",
    "pt-BR": "Falar sobre um tema",
    es: "Hablar sobre un tema",
  },
};
