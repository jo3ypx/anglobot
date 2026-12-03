/**
 * src/i18n/auth/password_recovery.ts
 *
 * Os dois ecrãs da recuperação de password (pages/password_recovery/): pedir o
 * link por email, e definir a password nova a partir do link recebido.
 */
import type { SupportedLanguage } from "../language";

/** As dezasseis chaves dos dois ecrãs da recuperação de password. */
export const authPasswordRecoveryTranslations: Record<string, Record<SupportedLanguage, string>> = {
  recoveryTitle: {
    "en-GB": "Recover password",
    "en-US": "Recover password",
    "pt-PT": "Recuperar palavra-passe",
    "pt-BR": "Recuperar senha",
    es: "Recuperar contraseña",
  },
  recoverySubtitle: {
    "en-GB": "Enter your email and we'll send you a link to reset your password",
    "en-US": "Enter your email and we'll send you a link to reset your password",
    "pt-PT": "Introduz o teu e-mail e enviar-te-emos um link para redefinir a tua palavra-passe",
    "pt-BR": "Digite seu e-mail e enviaremos um link para você redefinir sua senha",
    es: "Introduce tu correo electrónico y te enviaremos un enlace para restablecer tu contraseña",
  },
  registeredEmailPlaceholder: {
    "en-GB": "Enter your registered email",
    "en-US": "Enter your registered email",
    "pt-PT": "Introduz o teu endereço de e-mail registado",
    "pt-BR": "Digite seu e-mail cadastrado",
    es: "Introduce tu correo electrónico registrado",
  },
  sendRecoveryLink: {
    "en-GB": "Send recovery link",
    "en-US": "Send recovery link",
    "pt-PT": "Enviar link de recuperação",
    "pt-BR": "Enviar link de recuperação",
    es: "Enviar enlace de recuperación",
  },
  sendingLink: {
    "en-GB": "Sending link...",
    "en-US": "Sending link...",
    "pt-PT": "A enviar o link...",
    "pt-BR": "Enviando o link...",
    es: "Enviando el enlace...",
  },
  // Continuação da frase começada por `ifAccountExistsResend`, com o endereço
  // pelo meio. A primeira oração começa por minúscula de propósito; as duas
  // seguintes são frases próprias.
  checkInboxRecoveryBody: {
    "en-GB": "the link will be sent. You should receive it shortly. The link expires in 30 minutes.",
    "en-US": "the link will be sent. You should receive it shortly. The link expires in 30 minutes.",
    "pt-PT": "o link será enviado. Deverás recebê-lo em breve. O link expira dentro de 30 minutos.",
    "pt-BR": "o link será enviado. Você deve recebê-lo em breve. O link expira em 30 minutos.",
    es: "se enviará el enlace. Lo recibirás en breve. El enlace caduca en 30 minutos.",
  },
  newPasswordTitle: {
    "en-GB": "New password",
    "en-US": "New password",
    "pt-PT": "Nova palavra-passe",
    "pt-BR": "Nova senha",
    es: "Nueva contraseña",
  },
  newPasswordSubtitle: {
    "en-GB": "Choose a strong password for your account",
    "en-US": "Choose a strong password for your account",
    "pt-PT": "Escolhe uma palavra-passe segura para a tua conta",
    "pt-BR": "Escolha uma senha forte para sua conta",
    es: "Elige una contraseña segura para tu cuenta",
  },
  setNewPassword: {
    "en-GB": "Set new password",
    "en-US": "Set new password",
    "pt-PT": "Definir nova palavra-passe",
    "pt-BR": "Definir nova senha",
    es: "Establecer una nueva contraseña",
  },
  updating: {
    "en-GB": "Updating...",
    "en-US": "Updating...",
    "pt-PT": "A atualizar...",
    "pt-BR": "Atualizando...",
    es: "Actualizando...",
  },
  passwordUpdatedTitle: {
    "en-GB": "Password updated",
    "en-US": "Password updated",
    "pt-PT": "Palavra-passe atualizada",
    "pt-BR": "Senha atualizada",
    es: "Contraseña actualizada",
  },
  passwordUpdatedBody: {
    "en-GB": "Your password has been changed successfully. You can now log in",
    "en-US": "Your password has been changed successfully. You can now log in",
    "pt-PT": "A tua palavra-passe foi alterada com sucesso. Já podes iniciar sessão",
    "pt-BR": "Sua senha foi alterada com sucesso. Agora você pode fazer login",
    es: "Tu contraseña se ha cambiado correctamente. Ya puedes iniciar sesión",
  },
  goToLogin: {
    "en-GB": "Go to login",
    "en-US": "Go to login",
    "pt-PT": "Ir para o início de sessão",
    "pt-BR": "Ir para o login",
    es: "Ir a iniciar sesión",
  },
  invalidOrExpiredLink: {
    "en-GB": "Invalid or expired link",
    "en-US": "Invalid or expired link",
    "pt-PT": "Link inválido ou expirado",
    "pt-BR": "Link inválido ou expirado",
    es: "Enlace inválido o caducado",
  },
  resetLinkExpired: {
    "en-GB": "This reset link has expired. Request a new one",
    "en-US": "This reset link has expired. Request a new one",
    "pt-PT": "Este link de recuperação expirou. Solicita um novo",
    "pt-BR": "Este link de recuperação expirou. Solicite um novo",
    es: "Este enlace de recuperación ha caducado. Solicita uno nuevo",
  },
  resetLinkUsed: {
    "en-GB": "This reset link was already used. Request a new one if you need to",
    "en-US": "This reset link was already used. Request a new one if you need to",
    "pt-PT": "Este link de recuperação já foi utilizado. Solicita um novo, se necessário",
    "pt-BR": "Este link de recuperação já foi usado. Solicite um novo, se necessário",
    es: "Este enlace de recuperación ya se ha utilizado. Solicita uno nuevo si lo necesitas",
  },
};
