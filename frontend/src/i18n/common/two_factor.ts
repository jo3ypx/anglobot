/**
 * src/i18n/common/two_factor.ts
 *
 * A verificação em dois passos. É uma funcionalidade só, mostrada em três
 * sítios: o passo do onboarding, as definições do perfil e o pedido do
 * código no login.
 */
import type { SupportedLanguage } from "../language";

/** Textos da verificação em dois passos. */
export const twoFactorTranslations: Record<string, Record<SupportedLanguage, string>> = {
  backupCodesCopied: {
    "en-GB": "Copied. Paste them somewhere safe before you continue",
    "en-US": "Copied. Paste them somewhere safe before you continue",
    "pt-PT": "Copiados. Cola-os num sítio seguro antes de continuar",
    "pt-BR": "Copiados. Cole-os em um lugar seguro antes de continuar",
    es: "Copiados. Pégalos en un lugar seguro antes de continuar",
  },
  backupCodesLostHint: {
    "en-GB": "If you lose them, you can generate a new set in this section with your password",
    "en-US": "If you lose them, you can generate a new set in this section with your password",
    "pt-PT": "Se os perderes, podes gerar um lote novo nesta secção com a tua palavra-passe",
    "pt-BR": "Se você os perder, pode gerar um lote novo nesta seção com sua senha",
    es: "Si los pierdes, puedes generar un lote nuevo en esta sección con tu contraseña",
  },
  backupCodesWarning: {
    "en-GB": "Save these backup codes somewhere safe. Each one can be used once if you lose access to your authenticator app. They won't be shown again",
    "en-US": "Save these backup codes somewhere safe. Each one can be used once if you lose access to your authenticator app. They won't be shown again",
    "pt-PT": "Guarda estes códigos de recuperação num sítio seguro. Cada um só pode ser usado uma vez, se perderes o acesso à tua aplicação de autenticação. Não voltam a ser mostrados",
    "pt-BR": "Guarde estes códigos de recuperação em um lugar seguro. Cada um só pode ser usado uma vez, caso você perca o acesso ao aplicativo de autenticação. Eles não serão mostrados novamente",
    es: "Guarda estos códigos de recuperación en un lugar seguro. Cada uno se puede usar una vez si pierdes el acceso a tu app autenticadora. No se mostrarán de nuevo",
  },
  copyBackupCodes: {
    "en-GB": "Copy the codes",
    "en-US": "Copy the codes",
    "pt-PT": "Copiar os códigos",
    "pt-BR": "Copiar os códigos",
    es: "Copiar los códigos",
  },
  disableTwoFactor: {
    "en-GB": "Disable two-Factor authentication",
    "en-US": "Disable two-Factor authentication",
    "pt-PT": "Desativar autenticação de dois fatores",
    "pt-BR": "Desativar autenticação de dois fatores",
    es: "Desactivar autenticación de dos factores",
  },
  enableTwoFactor: {
    "en-GB": "Enable two-Factor authentication",
    "en-US": "Enable two-Factor authentication",
    "pt-PT": "Ativar autenticação de dois fatores",
    "pt-BR": "Ativar autenticação de dois fatores",
    es: "Activar autenticación de dos factores",
  },
  iSavedMyCodes: {
    "en-GB": "I've saved my codes",
    "en-US": "I've saved my codes",
    "pt-PT": "Guardei os meus códigos",
    "pt-BR": "Salvei meus códigos",
    es: "He guardado mis códigos",
  },
  twoFactorAlreadyEnabled: {
    "en-GB": "Two-factor authentication is already enabled",
    "en-US": "Two-factor authentication is already enabled",
    "pt-PT": "A autenticação de dois fatores já está ativa",
    "pt-BR": "A autenticação de dois fatores já está ativa",
    es: "La autenticación de dos factores ya está activada",
  },
  twoFactorAuth: {
    "en-GB": "Two-Factor Authentication",
    "en-US": "Two-Factor Authentication",
    "pt-PT": "Autenticação de Dois Fatores",
    "pt-BR": "Autenticação de Dois Fatores",
    es: "Autenticación de Dos Factores",
  },
  twoFactorDesc: {
    "en-GB": "Add an extra layer of security to your account using an authenticator app",
    "en-US": "Add an extra layer of security to your account using an authenticator app",
    "pt-PT": "Adiciona uma camada extra de segurança à tua conta, usando uma aplicação de autenticação",
    "pt-BR": "Adicione uma camada extra de segurança à sua conta usando um aplicativo de autenticação",
    es: "Añade una capa extra de seguridad a tu cuenta usando una app autenticadora",
  },
  twoFactorDisableFailed: {
    "en-GB": "Could not disable two-factor authentication",
    "en-US": "Could not disable two-factor authentication",
    "pt-PT": "Não foi possível desativar a autenticação de dois fatores",
    "pt-BR": "Não foi possível desativar a autenticação de dois fatores",
    es: "No se pudo desactivar la autenticación de dos factores",
  },
  twoFactorEnableFailed: {
    "en-GB": "Could not enable two-factor authentication",
    "en-US": "Could not enable two-factor authentication",
    "pt-PT": "Não foi possível ativar a autenticação de dois fatores",
    "pt-BR": "Não foi possível ativar a autenticação de dois fatores",
    es: "No se pudo activar la autenticación de dos factores",
  },
  twoFactorEnabledSuccess: {
    "en-GB": "Two-factor authentication is now enabled",
    "en-US": "Two-factor authentication is now enabled",
    "pt-PT": "A autenticação de dois fatores está agora ativa",
    "pt-BR": "A autenticação de dois fatores agora está ativa",
    es: "La autenticación de dos factores ya está activa",
  },
  twoFactorIsEnabled: {
    "en-GB": "Two-factor authentication is enabled on your account",
    "en-US": "Two-factor authentication is enabled on your account",
    "pt-PT": "A autenticação de dois fatores está ativa na tua conta",
    "pt-BR": "A autenticação de dois fatores está ativa na sua conta",
    es: "La autenticación de dos factores está activa en tu cuenta",
  },
  twoFactorNotEnabled: {
    "en-GB": "Two-factor authentication is not enabled",
    "en-US": "Two-factor authentication is not enabled",
    "pt-PT": "A autenticação de dois fatores não está ativa",
    "pt-BR": "A autenticação de dois fatores não está ativa",
    es: "La autenticación de dos factores no está activada",
  },
  twoFactorSetupCodeProgress: {
    "en-GB": "{count} of 6 digits",
    "en-US": "{count} of 6 digits",
    "pt-PT": "{count} de 6 dígitos",
    "pt-BR": "{count} de 6 dígitos",
    es: "{count} de 6 dígitos",
  },
  twoFactorSetupInstructions: {
    "en-GB": "Scan this QR code with your authenticator app, then enter the 6-digit code it shows",
    "en-US": "Scan this QR code with your authenticator app, then enter the 6-digit code it shows",
    "pt-PT": "Digitaliza este código QR com a tua aplicação de autenticação e introduz o código de 6 dígitos que ela mostrar",
    "pt-BR": "Escaneie este código QR com seu aplicativo de autenticação e digite o código de 6 dígitos exibido",
    es: "Escanea este código QR con tu app autenticadora e introduce el código de 6 dígitos que muestre",
  },
  twoFactorSetupNotStarted: {
    "en-GB": "Start the setup again to get a new QR code",
    "en-US": "Start the setup again to get a new QR code",
    "pt-PT": "Recomeça a configuração para obteres um novo código QR",
    "pt-BR": "Recomece a configuração para obter um novo código QR",
    es: "Vuelve a empezar la configuración para obtener un nuevo código QR",
  },
  twoFactorSetupSkip: {
    "en-GB": "Skip for now",
    "en-US": "Skip for now",
    "pt-PT": "Saltar por agora",
    "pt-BR": "Pular por agora",
    es: "Omitir por ahora",
  },
  twoFactorSetupStartFailed: {
    "en-GB": "Could not start setup",
    "en-US": "Could not start setup",
    "pt-PT": "Não foi possível iniciar a configuração",
    "pt-BR": "Não foi possível iniciar a configuração",
    es: "No se pudo iniciar la configuración",
  },
  twoFactorSetupWelcome: {
    "en-GB": "You asked for two-step verification when you signed up. Set it up now with your authenticator app, or do it later in your profile",
    "en-US": "You asked for two-step verification when you signed up. Set it up now with your authenticator app, or do it later in your profile",
    "pt-PT": "Pediste a verificação em dois passos no registo. Podes configurá-la agora com a tua aplicação de autenticação, ou mais tarde no teu perfil",
    "pt-BR": "Você pediu a verificação em duas etapas no cadastro. Pode configurá-la agora com seu aplicativo de autenticação, ou depois no seu perfil",
    es: "Pediste la verificación en dos pasos al registrarte. Puedes configurarla ahora con tu app autenticadora, o más tarde en tu perfil",
  },
  regenerateBackupCodes: {
    "en-GB": "Generate new backup codes",
    "en-US": "Generate new backup codes",
    "pt-PT": "Gerar códigos novos",
    "pt-BR": "Gerar códigos novos",
    es: "Generar códigos nuevos",
  },
  regenerateBackupCodesWarning: {
    "en-GB": "Generating a new set makes the current codes stop working",
    "en-US": "Generating a new set makes the current codes stop working",
    "pt-PT": "Gerar um lote novo faz os códigos atuais deixarem de servir",
    "pt-BR": "Gerar um lote novo faz os códigos atuais deixarem de servir",
    es: "Generar un lote nuevo hace que los códigos actuales dejen de servir",
  },
  twoFactorRegenerateFailed: {
    "en-GB": "Could not generate new backup codes. Check your password and try again",
    "en-US": "Could not generate new backup codes. Check your password and try again",
    "pt-PT": "Não foi possível gerar códigos novos. Confirma a palavra-passe e tenta de novo",
    "pt-BR": "Não foi possível gerar códigos novos. Confirme a senha e tente de novo",
    es: "No se han podido generar códigos nuevos. Comprueba tu contraseña e inténtalo de nuevo",
  },
  verifyCode: {
    "en-GB": "Verify",
    "en-US": "Verify",
    "pt-PT": "Verificar",
    "pt-BR": "Verificar",
    es: "Verificar",
  },
};
