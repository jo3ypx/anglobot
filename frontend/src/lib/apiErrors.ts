/**
 * src/lib/apiErrors.ts
 *
 * Leitura das respostas de erro da API e escolha do texto a mostrar.
 *
 * O backend responde sempre `{ message, code, extra }`
 * (backend/api/core/exception_handlers.py). `message` está em inglês e pode
 * ser técnica, por isso nunca é mostrada: o ecrã traduz `code` com
 * API_ERROR_KEYS e, nos erros de validação, os códigos de cada campo
 * (`extra.field_codes`) com FIELD_ERROR_KEYS. Um código sem chave usa a
 * mensagem genérica do contexto.
 */

/** Corpo de uma resposta de erro da API. */
interface ApiErrorBody {
  /** Texto do erro em inglês, muitas vezes técnico: nunca é mostrado ao aluno. */
  message?: string;
  /** Código do erro, traduzido por `apiErrorKey`. */
  code?: string;
  /** Detalhes do erro; que campos vêm depende do código. */
  extra?: {
    /** Campo do pedido a que o erro se refere. */
    field?: string;
    /** Códigos dos erros de validação, por campo. */
    field_codes?: Record<string, string[] | string>;
    /** Data ISO 8601 da próxima tentativa, nos períodos de espera. */
    next_available?: string;
  };
}

/** Chave de tradução de cada código de erro com texto próprio. */
const API_ERROR_KEYS: Record<string, string> = {
  captcha_failed: "captchaFailed",
  throttled: "tooManyAttempts",
  no_active_account: "invalidCredentials",
  // Bloqueio por entradas falhadas: é por endereço de origem, não por
  // conta, por isso dizê-lo não revela se a conta existe.
  login_locked_out: "loginLockedOut",
  authentication_failed: "invalidCredentials",
  invalid_code: "invalidCode",
  login_attempt_expired: "loginAttemptExpired",
  invalid_login_attempt: "loginAttemptExpired",
  too_many_attempts: "tooManyCodeAttempts",
  incorrect_password: "currentPasswordIncorrect",
  no_password_set: "noPasswordSet",
  two_factor_already_enabled: "twoFactorAlreadyEnabled",
  two_factor_not_enabled: "twoFactorNotEnabled",
  two_factor_setup_not_started: "twoFactorSetupNotStarted",
  recording_too_large: "recordingTooLarge",
  recording_limit_reached: "recordingLimitReached",
  // Correcção automática indisponível: a tentativa não tem nota e ficou
  // marcada como falha técnica, que o período de espera exclui
  // (backend/api/services/exam/exam.py: _exam_technical_failure).
  scoring_unavailable: "scoringUnavailable",
};

/** Chave de tradução de cada código de erro de validação, por campo. */
const FIELD_ERROR_KEYS: Record<string, Record<string, string>> = {
  email: {
    required: "emailRequired",
    blank: "emailRequired",
    invalid: "emailInvalid",
  },
  password: {
    required: "passwordRequired",
    blank: "passwordRequired",
    min_length: "passwordMinLength",
    max_length: "passwordTooLong",
    password_too_short: "passwordMinLength",
    password_too_common: "passwordTooCommon",
    password_entirely_numeric: "passwordEntirelyNumeric",
    password_too_similar: "passwordTooSimilar",
    password_context_word: "passwordContextWord",
  },
  confirm_password: {
    required: "confirmPasswordRequired",
    blank: "confirmPasswordRequired",
    max_length: "passwordTooLong",
    password_mismatch: "passwordsDoNotMatch",
  },
  current_password: {
    required: "currentPasswordRequired",
    blank: "currentPasswordRequired",
    max_length: "passwordTooLong",
  },
  terms_accepted: {
    terms_not_accepted: "mustAcceptTerms",
  },
  interests: {
    interests_too_few: "interestsTooFew",
  },
};

/**
 * Lê o corpo de erro de uma resposta. Um corpo que não é JSON (por exemplo,
 * o HTML do bloqueio do django-axes) dá um objecto vazio.
 */
export async function readApiError(res: Response): Promise<ApiErrorBody> {
  try {
    const data: unknown = await res.json();
    return data && typeof data === "object" ? (data as ApiErrorBody) : {};
  } catch {
    return {};
  }
}

/** Chave de tradução do código de erro, ou `fallbackKey` sem chave própria. */
export function apiErrorKey(code: string | undefined, fallbackKey: string): string {
  return (code && API_ERROR_KEYS[code]) || fallbackKey;
}

/**
 * Chave de tradução do primeiro erro de validação de `field`, ou null sem
 * erro nesse campo ou sem chave para o código.
 */
export function fieldErrorKey(body: ApiErrorBody, field: string): string | null {
  const codes = body.extra?.field_codes?.[field];
  const list = Array.isArray(codes) ? codes : codes ? [codes] : [];
  const keys = FIELD_ERROR_KEYS[field] ?? {};
  for (const code of list) {
    if (keys[code]) return keys[code];
  }
  return null;
}
