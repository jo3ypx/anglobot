/**
 * src/i18n/auth/home.ts
 *
 * A página de entrada (pages/auth/AuthHome.tsx): a frase do painel da
 * esquerda, o selector de língua e o passo de verificação em dois passos que
 * aparece depois de uma password correcta.
 */
import type { SupportedLanguage } from "../language";

/** As nove chaves da página de entrada e do passo de dois factores. */
export const authHomeTranslations: Record<string, Record<SupportedLanguage, string>> = {
  authHeroQuote: {
    "en-GB": "\u201cLearn English every day, five minutes at a time\u201d",
    "en-US": "\u201cLearn English every day, five minutes at a time\u201d",
    "pt-PT": "\u201cAprende inglês todos os dias, cinco minutos de cada vez\u201d",
    "pt-BR": "\u201cAprenda inglês todos os dias, cinco minutos por vez\u201d",
    es: "\u201cAprende inglés todos los días, cinco minutos cada vez\u201d",
  },
  authHeroFeature1Title: {
    "en-GB": "Lessons that adapt to you",
    "en-US": "Lessons that adapt to you",
    "pt-PT": "Aulas que se adaptam a ti",
    "pt-BR": "Aulas que se adaptam a você",
    es: "Lecciones que se adaptan a ti",
  },
  authHeroFeature1Body: {
    "en-GB": "The roadmap adjusts to your level, from A1 to C2",
    "en-US": "The roadmap adjusts to your level, from A1 to C2",
    "pt-PT": "O plano de estudos adapta-se ao teu nível, desde o A1 até ao C2",
    "pt-BR": "O plano de estudos se adapta ao seu nível, do A1 ao C2",
    es: "El plan de estudios se adapta a tu nivel, desde el A1 hasta el C2",
  },
  authHeroFeature2Title: {
    "en-GB": "Speak from day one",
    "en-US": "Speak from day one",
    "pt-PT": "Fala desde o primeiro dia",
    "pt-BR": "Fale desde o primeiro dia",
    es: "Habla desde el primer día",
  },
  authHeroFeature2Body: {
    "en-GB": "Practise conversation with AngloBot, with no judgement",
    "en-US": "Practice conversation with AngloBot, with no judgment",
    "pt-PT": "Pratica conversação com o AngloBot, sem julgamentos",
    "pt-BR": "Pratique conversação com o AngloBot, sem julgamentos",
    es: "Practica la conversación con AngloBot, sin juicio",
  },
  authHeroFeature3Title: {
    "en-GB": "Five minutes is enough",
    "en-US": "Five minutes is enough",
    "pt-PT": "Cinco minutos bastam",
    "pt-BR": "Cinco minutos bastam",
    es: "Cinco minutos son suficientes",
  },
  authHeroFeature3Body: {
    "en-GB": "Short daily streaks are how the habit sticks",
    "en-US": "Short daily streaks are how the habit sticks",
    "pt-PT": "Sequências curtas e diárias para o hábito pegar",
    "pt-BR": "Sequências curtas e diárias para o hábito pegar",
    es: "Rachas cortas y diarias para que el hábito se pegue",
  },
  authLanguageSelectorLabel: {
    "en-GB": "Choose display language",
    "en-US": "Choose display language",
    "pt-PT": "Escolhe o idioma de visualização",
    "pt-BR": "Escolha o idioma de exibição",
    es: "Elige el idioma de visualización",
  },
  twoFactorTitle: {
    "en-GB": "Two-factor authentication",
    "en-US": "Two-factor authentication",
    "pt-PT": "Autenticação de dois fatores",
    "pt-BR": "Autenticação de dois fatores",
    es: "Autenticación de dos factores",
  },
  twoFactorBody: {
    "en-GB": "Enter the 6-digit code from your authenticator app",
    "en-US": "Enter the 6-digit code from your authenticator app",
    "pt-PT": "Introduz o código de 6 dígitos da tua aplicação de autenticação",
    "pt-BR": "Digite o código de 6 dígitos do seu aplicativo de autenticação",
    es: "Introduce el código de 6 dígitos de tu aplicación de autenticación",
  },
  twoFactorCodeProgress: {
    "en-GB": "{count} of 6 digits",
    "en-US": "{count} of 6 digits",
    "pt-PT": "{count} de 6 dígitos",
    "pt-BR": "{count} de 6 dígitos",
    es: "{count} de 6 dígitos",
  },
  twoFactorBackupHint: {
    "en-GB": "Lost access to your app? You can use a backup code instead",
    "en-US": "Lost access to your app? You can use a backup code instead",
    "pt-PT": "Perdeste o acesso à aplicação? Podes usar um código de recuperação",
    "pt-BR": "Perdeu o acesso ao aplicativo? Você pode usar um código de recuperação",
    es: "¿Has perdido el acceso a la aplicación? Puedes utilizar un código de recuperación",
  },
  invalidCode: {
    "en-GB": "Invalid code. Please try again",
    "en-US": "Invalid code. Please try again",
    "pt-PT": "Código inválido. Tenta novamente",
    "pt-BR": "Código inválido. Tente novamente",
    es: "Código inválido. Inténtalo de nuevo",
  },
  checkInboxRegisterBody: {
    "en-GB": "We've sent a verification link to your email address. Click the link to activate your account. The link expires in 24 hours",
    "en-US": "We've sent a verification link to your email address. Click the link to activate your account. The link expires in 24 hours",
    "pt-PT": "Enviámos um link de verificação para o teu endereço de e-mail. Clica no link para ativar a tua conta. O link expira dentro de 24 horas",
    "pt-BR": "Enviamos um link de verificação para o seu endereço de e-mail. Clique no link para ativar sua conta. O link expira em 24 horas",
    es: "Te hemos enviado un enlace de verificación a tu dirección de correo electrónico. Haz clic en el enlace para activar tu cuenta. El enlace caduca en 24 horas",
  },
  logIn: {
    "en-GB": "Log in",
    "en-US": "Log in",
    "pt-PT": "Entrar",
    "pt-BR": "Entrar",
    es: "Iniciar sesión",
  },
};
