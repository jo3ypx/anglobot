/**
 * src/i18n/onboarding/interests.ts
 *
 * Último ecrã do onboarding (Interests.tsx): nomes dos interesses (usados
 * também no perfil), aviso do teste de nivelamento e modal de entrada na
 * avaliação.
 */
import type { SupportedLanguage } from "../language";

/** Nomes dos interesses e textos do último ecrã do onboarding. */
export const onboardingInterestsTranslations: Record<string, Record<SupportedLanguage, string>> = {
  yourInterests: {
    "en-GB": "Your interests",
    "en-US": "Your interests",
    "pt-PT": "Os teus interesses",
    "pt-BR": "Seus interesses",
    es: "Tus intereses",
  },
  interestsSubtitle: {
    "en-GB": "I'll use these to suggest topics we can talk about",
    "en-US": "I'll use these to suggest topics we can talk about",
    "pt-PT": "Vou usar isto para sugerir temas sobre os quais possamos conversar",
    "pt-BR": "Vou usar isso para sugerir assuntos sobre os quais podemos conversar",
    es: "Voy a utilizarlos para proponer temas de los que podamos hablar",
  },
  choose2orMore: {
    "en-GB": "Choose 2 or more topics",
    "en-US": "Choose 2 or more topics",
    "pt-PT": "Escolhe 2 ou mais tópicos",
    "pt-BR": "Escolha 2 ou mais tópicos",
    es: "Elige 2 o más tópicos",
  },
  languageAssessment: {
    "en-GB": "Language assessment",
    "en-US": "Language assessment",
    "pt-PT": "Avaliação de proficiência linguística",
    "pt-BR": "Avaliação de proficiência linguística",
    es: "Evaluación del idioma",
  },
  assessmentPoint1: {
    "en-GB": "The test adapts to your answers - try to choose the right answer according to you.",
    "en-US": "The test adapts to your answers - try to choose the right answer according to you.",
    "pt-PT": "O teste adapta-se às tuas respostas - tenta escolher a resposta certa, na tua opinião.",
    "pt-BR": "O teste se adapta às suas respostas - tente escolher a resposta certa de acordo com o que você acha.",
    es: "El test se adapta a tus respuestas - intenta elegir la respuesta que te parezca correcta.",
  },
  assessmentPoint2: {
    "en-GB": "Any exit during the test will restart it from the beginning. Security measures are also implemented to prevent cheating.",
    "en-US": "Any exit during the test will restart it from the beginning. Security measures are also implemented to prevent cheating.",
    "pt-PT": "Se saires do teste a qualquer momento, este será reiniciado desde o início. Foram também implementadas medidas de segurança para impedir fraudes.",
    "pt-BR": "Qualquer saída durante o teste fará com que ele recomece do início. Também foram implementadas medidas de segurança para impedir fraudes.",
    es: "Si sales en cualquier momento durante la prueba, esta se reiniciará desde el principio. Además, se han implementado medidas de seguridad para evitar las trampas.",
  },
  assessmentPoint3: {
    "en-GB": "Once complete, you will be placed at the right starting point in your learning journey.",
    "en-US": "Once complete, you will be placed at the right starting point in your learning journey.",
    "pt-PT": "Assim que concluires, serás encaminhado para o ponto de partida adequado na tua jornada de aprendizagem.",
    "pt-BR": "Assim que concluir, você será direcionado para o ponto de partida certo em sua jornada de aprendizado.",
    es: "Una vez completado, se te situará en el punto de partida adecuado en tu proceso de aprendizaje.",
  },
  storageBlocked: {
    "en-GB": "Your browser is blocking site storage, so your choices cannot be saved and the assessment cannot start. Allow site data for this page and try again.",
    "en-US": "Your browser is blocking site storage, so your choices cannot be saved and the assessment cannot start. Allow site data for this page and try again.",
    "pt-PT": "O teu navegador está a bloquear o armazenamento do site, pelo que as tuas escolhas não podem ser guardadas e a avaliação não pode começar. Autoriza os dados do site para esta página e tenta novamente.",
    "pt-BR": "Seu navegador está bloqueando o armazenamento do site, por isso suas escolhas não podem ser salvas e a avaliação não pode ser iniciada. Permita o armazenamento de dados do site para esta página e tente novamente.",
    es: "Tu navegador está bloqueando el almacenamiento del sitio web, por lo que no se pueden guardar tus opciones y la evaluación no puede comenzar. Permite el almacenamiento de datos de esta página e inténtalo de nuevo.",
  },
  enteringAssessment: {
    "en-GB": "Entering assessment...",
    "en-US": "Entering assessment...",
    "pt-PT": "A iniciar a avaliação...",
    "pt-BR": "Iniciando a avaliação...",
    es: "Iniciando la evaluación...",
  },
  preparingEnvironment: {
    "en-GB": "Preparing your personalised environment...",
    "en-US": "Preparing your personalized environment...",
    "pt-PT": "A preparar o teu ambiente personalizado...",
    "pt-BR": "Preparando seu ambiente personalizado...",
    es: "Preparando tu entorno personalizado...",
  },
  finishConfiguration: {
    "en-GB": "Finish configuration",
    "en-US": "Finish configuration",
    "pt-PT": "Concluir a configuração",
    "pt-BR": "Concluir a configuração",
    es: "Finalizar la configuración",
  },
  letsDoIt: {
    "en-GB": "Let's do it!",
    "en-US": "Let's do it!",
    "pt-PT": "Vamos lá!",
    "pt-BR": "Vamos nessa!",
    es: "¡Manos a la obra!",
  },
  notYet: {
    "en-GB": "I'm not ready yet",
    "en-US": "I'm not ready yet",
    "pt-PT": "Ainda não estou pronto",
    "pt-BR": "Ainda não estou pronto",
    es: "Todavía no estoy preparado",
  },
};
