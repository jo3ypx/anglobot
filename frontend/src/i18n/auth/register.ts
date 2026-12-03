/**
 * src/i18n/auth/register.ts
 *
 * O formulário de criação de conta (pages/auth/AuthHome.tsx): título,
 * subtítulo, o estado de espera e a opção de activar a verificação em dois
 * passos logo no registo.
 */
import type { SupportedLanguage } from "../language";

/** As sete chaves do formulário de criação de conta. */
export const authRegisterTranslations: Record<string, Record<SupportedLanguage, string>> = {
  registerTitle: {
    "en-GB": "Create account",
    "en-US": "Create account",
    "pt-PT": "Criar conta",
    "pt-BR": "Criar conta",
    es: "Crear cuenta",
  },
  registerSubtitle: {
    "en-GB": "Start your English journey today!",
    "en-US": "Start your English journey today!",
    "pt-PT": "Começa hoje mesmo a tua jornada no inglês!",
    "pt-BR": "Comece hoje mesmo sua jornada no inglês!",
    es: "¡Empieza hoy mismo tu aventura con el inglés!",
  },
  creatingAccount: {
    "en-GB": "Creating account...",
    "en-US": "Creating account...",
    "pt-PT": "A criar a conta...",
    "pt-BR": "Criando conta...",
    es: "Creando cuenta...",
  },
  registerEnableTwoFactor: {
    "en-GB": "Protect my account with two-step verification",
    "en-US": "Protect my account with two-step verification",
    "pt-PT": "Proteger a minha conta com a verificação em duas etapas",
    "pt-BR": "Proteger minha conta com a verificação em duas etapas",
    es: "Proteger mi cuenta con la verificación en dos pasos",
  },
  registerEnableTwoFactorHint: {
    "en-GB": "You will set it up with your authenticator app the first time you sign in",
    "en-US": "You will set it up with your authenticator app the first time you sign in",
    "pt-PT": "Vais configurá-la com a tua aplicação de autenticação na primeira vez que iniciares sessão",
    "pt-BR": "Você vai configurá-la com seu aplicativo autenticador na primeira vez que fizer login",
    es: "La configurarás con tu aplicación de autenticación la primera vez que inicies sesión",
  },
  emailAddressPlaceholder: {
    "en-GB": "Email address",
    "en-US": "Email address",
    "pt-PT": "Endereço de e-mail",
    "pt-BR": "Endereço de e-mail",
    es: "Dirección de correo electrónico",
  },
  confirmPasswordPlaceholder: {
    "en-GB": "Confirm password",
    "en-US": "Confirm password",
    "pt-PT": "Confirmar palavra-passe",
    "pt-BR": "Confirmar senha",
    es: "Confirmar contraseña",
  },
};
