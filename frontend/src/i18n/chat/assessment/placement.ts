/**
 * src/i18n/chat/assessment/placement.ts
 *
 * Placement: cartão da pergunta, modal "a calcular", modal do resultado e
 * mensagens de erro do teste.
 */
import type { SupportedLanguage } from "../../language";

/** Textos do teste de proficiência inicial: cartão da pergunta, modais de cálculo e de resultado, e erros. */
export const placementTranslations: Record<string, Record<SupportedLanguage, string>> = {
  questionLabel: {
    "en-GB": "Question",
    "en-US": "Question",
    "pt-PT": "Pergunta",
    "pt-BR": "Pergunta",
    es: "Pregunta",
  },
  placementTaskInstruction: {
    "en-GB": "Choose the answer that fits best",
    "en-US": "Choose the answer that fits best",
    "pt-PT": "Escolhe a resposta que melhor se adequa",
    "pt-BR": "Escolha a resposta mais adequada",
    es: "Elige la respuesta que mejor se ajuste",
  },
  placementCalculating: {
    "en-GB": "Calculating your level...",
    "en-US": "Calculating your level...",
    "pt-PT": "A calcular o teu nível...",
    "pt-BR": "Calculando seu nível...",
    es: "Calculando tu nivel...",
  },
  placementAnalysingResponses: {
    "en-GB": "Analysing your responses...",
    "en-US": "Analyzing your responses...",
    "pt-PT": "A analisar as tuas respostas...",
    "pt-BR": "Analisando suas respostas...",
    es: "Analizando tus respuestas...",
  },
  placementResultTitle: {
    "en-GB": "Your English level",
    "en-US": "Your English level",
    "pt-PT": "O teu Nível de inglês",
    "pt-BR": "Seu nível de inglês",
    es: "Tu nivel de inglés",
  },
  placementResultSub: {
    "en-GB": "Based on your placement test results",
    "en-US": "Based on your placement test results",
    "pt-PT": "Com base nos resultados do teu teste de proficiência inicial",
    "pt-BR": "Com base nos resultados do seu teste de nivelamento",
    es: "Según los resultados de tu prueba de nivel",
  },
  onboardingSaveFailed: {
    "en-GB": "We couldn't save your answers. Check your connection and try again",
    "en-US": "We couldn't save your answers. Check your connection and try again",
    "pt-PT": "Não foi possível guardar as tuas respostas. Verifica a tua ligação e tenta novamente",
    "pt-BR": "Não foi possível salvar suas respostas. Verifique sua conexão e tente novamente",
    es: "No hemos podido guardar tus respuestas. Comprueba tu conexión e inténtalo de nuevo",
  },
  onboardingUsernameTaken: {
    "en-GB": "That username was taken while you were taking the test. Pick another one in your profile settings",
    "en-US": "That username was taken while you were taking the test. Pick another one in your profile settings",
    "pt-PT": "Esse nome de utilizador foi ocupado enquanto fazias o teste. Escolhe outro nas definições do perfil",
    "pt-BR": "Esse nome de usuário foi ocupado enquanto você fazia o teste. Escolha outro nas configurações do perfil",
    es: "Ese nombre de usuario se ocupó mientras hacías la prueba. Elige otro en los ajustes de tu perfil",
  },
  startLearningCta: {
    "en-GB": "Start learning",
    "en-US": "Start learning",
    "pt-PT": "Começar a aprender",
    "pt-BR": "Começar a aprender",
    es: "Empezar a aprender",
  },
  settingUp: {
    "en-GB": "Setting up...",
    "en-US": "Setting up...",
    "pt-PT": "A preparar...",
    "pt-BR": "Preparando...",
    es: "Preparando...",
  },
  placementNoAnswersTitle: {
    "en-GB": "The time ran out",
    "en-US": "The time ran out",
    "pt-PT": "O tempo acabou",
    "pt-BR": "O tempo acabou",
    es: "Se acabó el tiempo",
  },
  placementNoAnswersBody: {
    "en-GB": "You did not answer any question, so there is no level to work out. Take the test again when you are ready",
    "en-US": "You did not answer any question, so there is no level to work out. Take the test again when you are ready",
    "pt-PT": "Não respondeste a nenhuma pergunta, por isso não é possível determinar o teu nível. Faz o teste novamente quando estiveres pronto",
    "pt-BR": "Você não respondeu a nenhuma pergunta, então não há nível para ser determinado. Faça o teste novamente quando estiver pronto",
    es: "No has respondido a ninguna pregunta, así que no hay ningún nivel que determinar. Vuelve a hacer la prueba cuando estés listo",
  },
  placementLostTitle: {
    "en-GB": "The attempt was lost",
    "en-US": "The attempt was lost",
    "pt-PT": "A tentativa perdeu-se",
    "pt-BR": "A tentativa foi perdida",
    es: "El intento se ha perdido",
  },
  placementLostBody: {
    "en-GB": "The test could not be closed, so there is no level to work out. Your answers were not kept. Take the test again from the start when you have a connection",
    "en-US": "The test could not be closed, so there is no level to work out. Your answers were not kept. Take the test again from the start when you have a connection",
    "pt-PT": "Não foi possível fechar o teste, por isso não há nível para apurar. As tuas respostas não ficaram guardadas. Faz o teste outra vez desde o início quando tiveres ligação",
    "pt-BR": "Não foi possível fechar o teste, então não há nível a ser apurado. Suas respostas não foram guardadas. Faça o teste de novo desde o começo quando tiver conexão",
    es: "No se ha podido cerrar la prueba, así que no hay ningún nivel que determinar. Tus respuestas no se han guardado. Vuelve a hacer la prueba desde el principio cuando tengas conexión",
  },
  placementRestart: {
    "en-GB": "Start over",
    "en-US": "Start over",
    "pt-PT": "Recomeçar do início",
    "pt-BR": "Recomeçar do início",
    es: "Empezar de nuevo",
  },
  placementTryAgain: {
    "en-GB": "Take the test again",
    "en-US": "Take the test again",
    "pt-PT": "Fazer o teste outra vez",
    "pt-BR": "Fazer o teste de novo",
    es: "Hacer la prueba otra vez",
  },
  placementProblemTitle: {
    "en-GB": "Something went wrong",
    "en-US": "Something went wrong",
    "pt-PT": "Alguma coisa correu mal",
    "pt-BR": "Algo deu errado",
    es: "Algo salió mal",
  },
  placementFailed: {
    "en-GB": "There was a problem with the placement test. Please try again",
    "en-US": "There was a problem with the placement test. Please try again",
    "pt-PT": "Houve um problema com o teste de proficiência inicial. Por favor, tenta novamente",
    "pt-BR": "Houve um problema com o teste de nivelamento. Por favor, tente novamente",
    es: "Ha habido un problema con la prueba de nivel. Por favor, inténtalo de nuevo",
  },
  placementStartFailed: {
    "en-GB": "Error starting the placement test. Please try again",
    "en-US": "Error starting the placement test. Please try again",
    "pt-PT": "Erro ao iniciar o teste de proficiência inicial. Por favor, tenta novamente",
    "pt-BR": "Erro ao iniciar o teste de nivelamento. Por favor, tente novamente",
    es: "Se ha producido un error al iniciar la prueba de nivel. Por favor, inténtalo de nuevo",
  },
  placementNextQuestionFailed: {
    "en-GB": "I could not load the next placement question. Please try again",
    "en-US": "I could not load the next placement question. Please try again",
    "pt-PT": "Não foi possível carregar a próxima pergunta de colocação. Por favor, tenta novamente",
    "pt-BR": "Não foi possível carregar a próxima questão de colocação. Por favor, tente novamente",
    es: "No he podido cargar la siguiente pregunta de la prueba de selección. Por favor, inténtalo de nuevo",
  },
  placementAnswerFailed: {
    "en-GB": "Your answer did not reach us. Nothing was lost — answer again when you have a connection. The clock keeps running, so you can start over instead",
    "en-US": "Your answer did not reach us. Nothing was lost — answer again when you have a connection. The clock keeps running, so you can start over instead",
    "pt-PT": "A tua resposta não chegou. Não se perdeu nada — responde outra vez quando tiveres ligação. O relógio não pára, por isso também podes recomeçar do início",
    "pt-BR": "Sua resposta não chegou. Nada foi perdido — responda de novo quando tiver conexão. O relógio não para, então você também pode recomeçar do começo",
    es: "Tu respuesta no ha llegado. No se ha perdido nada: responde otra vez cuando tengas conexión. El reloj no se detiene, así que también puedes empezar de nuevo",
  },
};
