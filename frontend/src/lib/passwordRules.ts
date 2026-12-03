/**
 * src/lib/passwordRules.ts
 *
 * Regras da password num só sítio, para o registo, a nova password e as
 * definições da conta dizerem o mesmo.
 *
 * Distingue três coisas:
 * - **requisitos**: as regras do servidor que o browser consegue verificar
 *   antes de submeter — o comprimento mínimo, a password só de algarismos e
 *   as palavras do contexto da aplicação. São as três primeiras de
 *   AUTH_PASSWORD_VALIDATORS (config/django/base.py) que não precisam de
 *   saber nada da conta nem de uma lista de 19 640 palavras;
 * - **aviso**: as duas regras do servidor que aqui não se verificam — a lista
 *   das passwords mais usadas, que não se manda para o browser, e a
 *   semelhança com os dados da conta, que no ecrã da nova password nem são
 *   conhecidos, porque o token não os revela. Ficam escritas por baixo da
 *   lista, para ninguém ser recusado por uma regra que nunca viu;
 * - **força**: conselho, não regra. É a barra, e uma password marcada como
 *   fraca que cumpra os requisitos é aceite.
 *
 * O comprimento máximo, 128 caracteres, é verificado pelo servidor e chega
 * como erro do pedido.
 *
 * As duas regras do aviso chegam como erro do pedido, traduzidas em
 * lib/apiErrors.ts.
 */

/** Comprimento mínimo da password, igual ao do servidor. */
export const PASSWORD_MIN_LENGTH = 8;

/**
 * Palavras do contexto da aplicação que a password não pode conter. É a lista
 * do `ContextWordValidator`, em `OPTIONS["words"]` do
 * `AUTH_PASSWORD_VALIDATORS` (config/django/base.py): mudar lá é mudar aqui,
 * senão o browser deixa passar o que o servidor recusa.
 */
const CONTEXT_WORDS = ["anglobot", "anglo", "english", "ingles"];

/**
 * Minúsculas e sem acentos, como o `_normalise` do validador do servidor
 * (api/core/password_validation.py): a comparação ignora maiúsculas e
 * diacríticos e procura a palavra dentro da password.
 */
function normalise(text: string): string {
  return text.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase();
}

/** A password contém uma das palavras do contexto? */
function hasContextWord(password: string): boolean {
  const candidate = normalise(password);
  return CONTEXT_WORDS.some((word) => candidate.includes(word));
}

/** Um requisito da password, com a chave do texto e se já está cumprido. */
export interface PasswordRequirement {
  /** Chave de tradução do texto do requisito. */
  key: string;
  /** true quando o que está escrito já cumpre este requisito. */
  met: boolean;
}

/**
 * Requisitos da password, pela ordem em que são mostrados.
 *
 * @param password Password escrita até agora ("" antes de escrever).
 */
export function passwordRequirements(password: string): PasswordRequirement[] {
  return [
    { key: "pwRuleMinLength", met: password.length >= PASSWORD_MIN_LENGTH },
    // As duas regras negativas contam-se como cumpridas com o campo vazio: a
    // lista diz o que falta fazer, e no início não falta nada destas duas.
    { key: "pwRuleNotOnlyDigits", met: !/^\d+$/.test(password) },
    { key: "pwRuleNoAppWords", met: !hasContextWord(password) },
  ];
}

/**
 * Chave do texto que enuncia as regras que o browser não verifica, por baixo
 * da lista de requisitos (`FieldRequirements`).
 */
export const PASSWORD_RULES_NOTE_KEY = "pwRuleServerNote";

/** Todos os requisitos cumpridos? */
export function passwordMeetsRules(password: string): boolean {
  return passwordRequirements(password).every((rule) => rule.met);
}

/**
 * Mensagem de cada requisito, para o erro por baixo do campo. A lista de
 * requisitos usa textos curtos (`pwRule*`); a linha de erro usa a frase
 * inteira, que é a mesma que o servidor devolve para a mesma regra.
 */
const PASSWORD_RULE_MESSAGE: Record<string, string> = {
  pwRuleMinLength: "passwordMinLength",
  // As mesmas frases que o servidor devolve para estas regras
  // (lib/apiErrors.ts), para o erro ser o mesmo venha de onde vier.
  pwRuleNotOnlyDigits: "passwordEntirelyNumeric",
  pwRuleNoAppWords: "passwordContextWord",
};

/**
 * Chave de tradução da mensagem do primeiro requisito por cumprir, ou
 * undefined quando a password os cumpre. É o que valida a submissão, para o
 * que bloqueia o envio ser exactamente o que a lista de requisitos mostra.
 *
 * @param password Password escrita.
 */
export function passwordRuleErrorKey(password: string): string | undefined {
  const failed = passwordRequirements(password).find((rule) => !rule.met);
  return failed ? PASSWORD_RULE_MESSAGE[failed.key] : undefined;
}

/** Força da password: 0 a 4, com a chave do texto e a cor da barra. */
export interface PasswordStrength {
  /** Pontuação de 0 (vazia) a 4, uma por barra. */
  score: number;
  /** Chave de tradução do rótulo ("Fraca", "Forte"…); "" com a password vazia. */
  labelKey: string;
  /** Classe de fundo da barra de força; "" com a password vazia. */
  color: string;
}

/**
 * Força da password, de 0 (vazia) a 4.
 *
 * Um ponto por cada: 8 caracteres, 12 caracteres, 16 caracteres, e usar pelo
 * menos três dos quatro tipos de carácter (minúscula, maiúscula, algarismo,
 * símbolo).
 */
export function passwordStrength(password: string): PasswordStrength {
  if (!password) return { score: 0, labelKey: "", color: "" };
  let score = 0;
  if (password.length >= PASSWORD_MIN_LENGTH) score++;
  if (password.length >= 12) score++;
  if (password.length >= 16) score++;
  const kinds = [/\p{Ll}/u, /\p{Lu}/u, /\p{Nd}/u, /[^\p{L}\p{N}\s]|_/u].filter(
    (kind) => kind.test(password),
  ).length;
  if (kinds >= 3) score++;
  if (score <= 1) return { score, labelKey: "pwStrengthWeak", color: "bg-red-500" };
  if (score === 2) return { score, labelKey: "pwStrengthFair", color: "bg-amber-500" };
  if (score === 3) return { score, labelKey: "pwStrengthGood", color: "bg-yellow-400" };
  return { score, labelKey: "pwStrengthStrong", color: "bg-emerald-500" };
}

/** Regras do username do onboarding, iguais às do servidor. */
export const USERNAME_MIN_LENGTH = 3;
/** Comprimento máximo do username. */
export const USERNAME_MAX_LENGTH = 30;
/** Caracteres permitidos no username: letras, dígitos, ponto, underscore e hífen. */
const USERNAME_ALLOWED = /^[A-Za-z0-9._-]*$/;

/** Requisitos do username, pela ordem em que são mostrados. */
export function usernameRequirements(username: string): PasswordRequirement[] {
  return [
    {
      key: "usernameRuleLength",
      met:
        username.length >= USERNAME_MIN_LENGTH && username.length <= USERNAME_MAX_LENGTH,
    },
    {
      key: "usernameRuleCharacters",
      met: username.length > 0 && USERNAME_ALLOWED.test(username),
    },
  ];
}
