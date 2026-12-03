/**
 * src/i18n/onboarding/layout.ts
 *
 * Traduções do OnboardingLayout.tsx — ecrã multi-função (dados perdidos,
 * escolha de username, conflito de conta, verificação de email). "username" e
 * "usernameAvailable" só são usadas aqui, porque o username é escolhido depois
 * da foto e do nome.
 */
import type { SupportedLanguage } from "../language";

/** Textos do invólucro do onboarding: dados perdidos, username, conflito de conta e verificação de email. */
export const onboardingLayoutTranslations: Record<string, Record<SupportedLanguage, string>> = {
  // Requisitos do username (lib/passwordRules.ts), mostrados enquanto o campo
  // está em uso e retirados quando estão cumpridos. Substituem a linha fixa
  // "Min. 3 · max. 30 characters · letters, numbers, _ . and - only.".
  usernameRuleLength: {
    "en-GB": "Between 3 and 30 characters",
    "en-US": "Between 3 and 30 characters",
    "pt-PT": "Entre 3 e 30 caracteres",
    "pt-BR": "Entre 3 e 30 caracteres",
    es: "Entre 3 y 30 caracteres",
  },
  usernameRuleCharacters: {
    "en-GB": "Letters, numbers, dot, dash or underscore",
    "en-US": "Letters, numbers, dot, dash or underscore",
    "pt-PT": "Letras, números, ponto, hífen ou underscore",
    "pt-BR": "Letras, números, ponto, hífen ou underscore",
    es: "Letras, números, punto, guion o guion bajo",
  },
  usernamePlaceholderExample: {
    "en-GB": "e.g. anna.silva",
    "en-US": "e.g. anna.silva",
    "pt-PT": "p. ex.: ana.silva",
    "pt-BR": "p. ex.: ana.silva",
    es: "p. ej.: ana.silva",
  },
  usernameChecking: {
    "en-GB": "Checking username...",
    "en-US": "Checking username...",
    "pt-PT": "A verificar o nome de utilizador...",
    "pt-BR": "Verificando o nome de usuário...",
    es: "Comprobando el nombre de usuario...",
  },
  usernameAvailable: {
    "en-GB": "is available!",
    "en-US": "is available!",
    "pt-PT": "está disponível!",
    "pt-BR": "está disponível!",
    es: "está disponible!",
  },
  dataLost: {
    "en-GB": "The choices you had made were lost when the page reloaded. Anything already saved to your account is still there. Start the setup again",
    "en-US": "The choices you had made were lost when the page reloaded. Anything already saved to your account is still there. Start the setup again",
    "pt-PT": "As opções que tinhas selecionado perderam-se quando a página foi recarregada. Tudo o que já estava guardado na tua conta continua lá. Recomeça a configuração",
    "pt-BR": "As opções que você havia definido foram perdidas quando a página foi recarregada. Tudo o que já estava salvo na sua conta continua lá. Recomece a configuração",
    es: "Las opciones que habías seleccionado se perdieron al recargar la página. Todo lo que ya hubieras guardado en tu cuenta sigue ahí. Vuelve a iniciar la configuración",
  },
  verifyEmail: {
    "en-GB": "Verify your email",
    "en-US": "Verify your email",
    "pt-PT": "Verifica o teu endereço de e-mail",
    "pt-BR": "Verifique seu e-mail",
    es: "Verifica tu correo electrónico",
  },
  verifyEmailBody: {
    "en-GB": "You need to verify your email address before you can continue. Check your inbox for the verification link we sent you",
    "en-US": "You need to verify your email address before you can continue. Check your inbox for the verification link we sent you",
    "pt-PT": "Tens de verificar o teu endereço de e-mail antes de poder continuar. Verifica a tua caixa de entrada para encontrar o link de verificação que te enviámos",
    "pt-BR": "Você precisa confirmar seu endereço de e-mail antes de poder continuar. Verifique sua caixa de entrada para encontrar o link de confirmação que enviamos para você",
    es: "Tienes que verificar tu dirección de correo electrónico antes de poder continuar. Comprueba tu bandeja de entrada para ver el enlace de verificación que te hemos enviado",
  },
  onboardingWelcomeTitle: {
    "en-GB": "Welcome to AngloBot!",
    "en-US": "Welcome to AngloBot!",
    "pt-PT": "Bem-vindo ao AngloBot!",
    "pt-BR": "Bem-vindo ao AngloBot!",
    es: "Bienvenido a AngloBot!",
  },
  onboardingWelcomePoint1: {
    "en-GB": "Fill in all the required information to personalise your learning experience.",
    "en-US": "Fill in all the required information to personalize your learning experience.",
    "pt-PT": "Preenche todas as informações necessárias para personalizar a tua experiência de aprendizagem.",
    "pt-BR": "Preencha todas as informações necessárias para personalizar sua experiência de aprendizagem.",
    es: "Rellena todos los datos necesarios para personalizar tu experiencia de aprendizaje.",
  },
  onboardingWelcomePoint2: {
    "en-GB": "At the end of the setup, you will complete a placement test to determine your English level and place you at the right starting point.",
    "en-US": "At the end of the setup, you will complete a placement test to determine your English level and place you at the right starting point.",
    "pt-PT": "No final da configuração, irás realizar um teste de proficiência inicial para determinar o teu nível de inglês e colocar-te no ponto de partida adequado.",
    "pt-BR": "Ao final da configuração, você fará um teste de nivelamento para determinar seu nível de inglês e definir o ponto de partida adequado para você.",
    es: "Al finalizar la configuración, realizarás una prueba de nivel para determinar tu nivel de inglés y asignarte el punto de partida adecuado.",
  },
  onboardingWelcomePoint3: {
    "en-GB": "If you refresh or leave at any point, you will lose your progress and start over.",
    "en-US": "If you refresh or leave at any point, you will lose your progress and start over.",
    "pt-PT": "Se atualizares a página ou saires a qualquer momento, perderás o teu progresso e terás de recomeçar do início.",
    "pt-BR": "Se você atualizar a página ou sair a qualquer momento, perderá seu progresso e terá que recomeçar do início.",
    es: "Si actualizas la página o sales en cualquier momento, perderás el progreso y tendrás que empezar de nuevo.",
  },
  onboardingWelcomeCta: {
    "en-GB": "Let's get started",
    "en-US": "Let's get started",
    "pt-PT": "Vamos começar",
    "pt-BR": "Vamos começar",
    es: "Empecemos",
  },
  continueJourney: {
    "en-GB": "Continue journey",
    "en-US": "Continue journey",
    "pt-PT": "Continuar jornada",
    "pt-BR": "Continuar jornada",
    es: "Continuar viaje",
  },
  restart: {
    "en-GB": "Restart",
    "en-US": "Restart",
    "pt-PT": "Reiniciar",
    "pt-BR": "Reiniciar",
    es: "Reiniciar",
  },
};
