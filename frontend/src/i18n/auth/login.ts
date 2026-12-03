/**
 * src/i18n/auth/login.ts
 *
 * O formulário de início de sessão (pages/auth/AuthHome.tsx): título,
 * subtítulo, o aviso de sessão expirada, o link de password esquecida e as
 * mensagens de erro do login.
 */
import type { SupportedLanguage } from "../language";

/** As onze chaves do formulário de início de sessão. */
export const authLoginTranslations: Record<string, Record<SupportedLanguage, string>> = {
  welcomeBack: {
    "en-GB": "Welcome back",
    "en-US": "Welcome back",
    "pt-PT": "Bem-vindo de volta",
    "pt-BR": "Bem-vindo de volta",
    es: "Bienvenido de nuevo",
  },
  welcomeBackSubtitle: {
    "en-GB": "Pick up where you left off and keep learning!",
    "en-US": "Pick up where you left off and keep learning!",
    "pt-PT": "Retoma de onde paraste e continua a aprender!",
    "pt-BR": "Retome de onde parou e continue aprendendo!",
    es: "¡Retoma donde lo dejaste y sigue aprendiendo!",
  },
  sessionExpiredBanner: {
    "en-GB": "Your session has expired. Please log in again",
    "en-US": "Your session has expired. Please log in again",
    "pt-PT": "A tua sessão expirou. Por favor, inicia sessão novamente",
    "pt-BR": "Sua sessão expirou. Por favor, faça login novamente",
    es: "Tu sesión ha caducado. Por favor, inicia sesión de nuevo",
  },
  forgotPassword: {
    "en-GB": "Forgot password?",
    "en-US": "Forgot password?",
    "pt-PT": "Esqueceste-te da palavra-passe?",
    "pt-BR": "Esqueceu a senha?",
    es: "¿Has olvidado la contraseña?",
  },
  // Linha neutra por baixo da mensagem genérica: não revela se a conta existe
  // (o servidor responde o mesmo a email errado, password errada e email por
  // verificar), e dá saída a quem se registou e não confirmou o email.
  loginFailedVerifyHint: {
    "en-GB": "If you have just signed up, check your inbox for the verification link.",
    "en-US": "If you have just signed up, check your inbox for the verification link.",
    "pt-PT": "Se te acabaste de registar, verifica a tua caixa de entrada para encontrar o link de verificação.",
    "pt-BR": "Se você acabou de se cadastrar, verifique sua caixa de entrada para encontrar o link de verificação.",
    es: "Si acabas de registrarte, comprueba tu bandeja de entrada para ver si has recibido el enlace de verificación.",
  },
  loginLockedOut: {
    "en-GB": "Too many failed attempts. Sign-in is blocked for a few minutes — try again shortly.",
    "en-US": "Too many failed attempts. Sign-in is blocked for a few minutes — try again shortly.",
    "pt-PT": "Demasiadas tentativas falhadas. A entrada fica bloqueada uns minutos — tenta daqui a pouco.",
    "pt-BR": "Muitas tentativas falhadas. A entrada fica bloqueada por alguns minutos — tente daqui a pouco.",
    es: "Demasiados intentos fallidos. El acceso queda bloqueado unos minutos; inténtalo en un rato.",
  },
  invalidCredentials: {
    "en-GB": "Invalid credentials. Please try again",
    "en-US": "Invalid credentials. Please try again",
    "pt-PT": "Credenciais inválidas. Por favor, tenta novamente",
    "pt-BR": "Credenciais inválidas. Por favor, tente novamente",
    es: "Credenciales inválidas. Por favor, inténtalo de nuevo",
  },
  usernamePlaceholder: {
    "en-GB": "Username or email",
    "en-US": "Username or email",
    "pt-PT": "Nome de utilizador ou e-mail",
    "pt-BR": "Nome de usuário ou e-mail",
    es: "Nombre de usuario o correo electrónico",
  },
  identifierRequired: {
    "en-GB": "Email or username is required",
    "en-US": "Email or username is required",
    "pt-PT": "É necessário introduzir um endereço de e-mail ou um nome de utilizador",
    "pt-BR": "É necessário introduzir um e-mail ou nome de usuário",
    es: "Es necesario introducir una dirección de correo electrónico o un nombre de usuario",
  },
  loginSuccessTitle: {
    "en-GB": "Login successful",
    "en-US": "Login successful",
    "pt-PT": "Início de sessão bem-sucedido",
    "pt-BR": "Login realizado com sucesso",
    es: "Inicio de sesión realizado con éxito",
  },
  loginSuccessSubtitle: {
    "en-GB": "Redirecting to your dashboard...",
    "en-US": "Redirecting to your dashboard...",
    "pt-PT": "A redirecionar para o teu painel...",
    "pt-BR": "Redirecionando para o seu painel...",
    es: "Redirigiendo a tu panel de control...",
  },
  loginFailedTitle: {
    "en-GB": "Login failed",
    "en-US": "Login failed",
    "pt-PT": "Falha ao iniciar sessão",
    "pt-BR": "Falha no login",
    es: "Error al iniciar sesión",
  },
};
