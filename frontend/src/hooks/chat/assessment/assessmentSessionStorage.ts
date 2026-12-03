/**
 * src/hooks/chat/assessment/assessmentSessionStorage.ts
 *
 * Marcadores usados para decidir o que fazer quando uma página de exame
 * de nível ou de Progress Check é aberta depois de um refresh
 * (`useChatSession.ts`, efeito de redirecção):
 *
 * - navegação intencional: variável em memória que indica que a página foi
 *   aberta pela aplicação e não por um refresh;
 * - sessão iniciada: existe uma sessão real no servidor (depois do
 *   primeiro "I'm ready"); um refresh leva ao dashboard, porque as
 *   respostas em memória perderam-se;
 * - resultado pendente: a avaliação terminou e o resultado ainda não foi
 *   fechado; um refresh volta a mostrar o resultado.
 *
 * Os marcadores de sessão e de resultado ficam em sessionStorage, com uma
 * chave por nível (exame) ou por código de unidade (Progress Check).
 * Todas as funções toleram um sessionStorage indisponível.
 */

/* ─── NAVEGAÇÃO INTENCIONAL ─────────────────────────────────────────────── */

/**
 * true durante 2 segundos depois de `markIntentionalAssessmentNav`. Fica em
 * memória e não em sessionStorage, porque o AuthContext pode limpar o
 * sessionStorage durante a navegação.
 */
let _intentionalAssessmentNav = false;
/** Temporizador que repõe `_intentionalAssessmentNav` a false. */
let _intentionalAssessmentNavTimeout: ReturnType<typeof setTimeout> | null = null;

/**
 * Assinala que a aplicação vai navegar para uma página de exame de nível
 * ou de Progress Check. Chamar imediatamente antes de navegar.
 *
 * A marca não é consumida na leitura: expira ao fim de 2 segundos, para
 * sobreviver às duas montagens do StrictMode em desenvolvimento. Serve as
 * navegações que a aplicação faz para a mesma página onde já está, que o
 * `isReloadOfPath` não distingue de um refresh.
 */
export function markIntentionalAssessmentNav(): void {
  _intentionalAssessmentNav = true;
  if (_intentionalAssessmentNavTimeout) clearTimeout(_intentionalAssessmentNavTimeout);
  _intentionalAssessmentNavTimeout = setTimeout(() => {
    _intentionalAssessmentNav = false;
    _intentionalAssessmentNavTimeout = null;
  }, 2000);
}

/**
 * A entrada de navegação do separador, ou null quando o browser não a dá.
 *
 * Descreve o último carregamento completo do documento: o `type` diz como foi
 * feito e o `name` é o URL carregado.
 */
function navigationEntry(): PerformanceNavigationTiming | null {
  try {
    const entries = performance.getEntriesByType("navigation");
    return (entries[0] as PerformanceNavigationTiming | undefined) ?? null;
  } catch {
    return null;
  }
}

/**
 * Indica se `pathname` está aberto por um refresh **desta** página.
 *
 * O tipo de navegação sozinho não serve: descreve o último carregamento
 * completo do separador e continua a dizer "reload" em todas as navegações
 * seguintes dentro da aplicação. É preciso saber também qual foi a página
 * recarregada, e essa vem do `name` da mesma entrada.
 *
 * O `name` e não uma leitura de `location.pathname` feita ao importar este
 * módulo: ele viaja no pedaço de código do chat (dist: o pedaço partilhado por
 * ChatInterface, Lessons e Practice), que só é avaliado quando uma dessas
 * páginas abre. Num onboarding, a primeira é a do teste de nivelamento, e
 * nesse instante o `location` é já o dela — a comparação dava sempre
 * verdadeira e o aluno era devolvido ao primeiro passo
 * (hooks/chat/useChatSession.ts, efeito de redirecção).
 *
 * @param pathname Caminho a verificar (`location.pathname`).
 * @returns false durante a janela de `markIntentionalAssessmentNav`.
 */
export function isReloadOfPath(pathname: string): boolean {
  if (_intentionalAssessmentNav) return false;

  const entry = navigationEntry();
  if (!entry || entry.type !== "reload") return false;

  try {
    return new URL(entry.name, window.location.origin).pathname === pathname;
  } catch {
    return false;
  }
}

/* ─── EXAME DE NÍVEL ────────────────────────────────────────────────────── */

/** Prefixo da chave de sessão iniciada do exame; a chave termina no nível. */
const EXAM_SESSION_STARTED_PREFIX = "anglobot_exam_session_started_";

/**
 * Marca que existe uma sessão de exame real para o nível.
 *
 * @param level Nível CEFR do exame.
 */
export function markExamSessionStarted(level: string): void {
  try {
    sessionStorage.setItem(`${EXAM_SESSION_STARTED_PREFIX}${level}`, "1");
  } catch {
    // Sem sessionStorage, um refresh antes do primeiro "I'm ready" também
    // leva ao dashboard.
  }
}

/**
 * Apaga a marca de sessão de exame iniciada.
 *
 * @param level Nível CEFR do exame.
 */
export function clearExamSessionStarted(level: string): void {
  try {
    sessionStorage.removeItem(`${EXAM_SESSION_STARTED_PREFIX}${level}`);
  } catch {
    // sessionStorage indisponível: não há marca para apagar.
  }
}

/**
 * Indica se existe uma sessão de exame real para o nível.
 *
 * @param level Nível CEFR do exame.
 * @returns true quando a marca existe ou quando o sessionStorage não pode
 *   ser lido (nesse caso prevalece a redirecção para o dashboard).
 */
export function hasExamSessionStarted(level: string): boolean {
  try {
    return (
      sessionStorage.getItem(`${EXAM_SESSION_STARTED_PREFIX}${level}`) === "1"
    );
  } catch {
    return true;
  }
}

/** Prefixo da chave do resultado pendente do exame; a chave termina no nível. */
const EXAM_RESULT_PENDING_PREFIX = "anglobot_exam_result_pending_";

/**
 * Guarda o resultado final do exame até o candidato sair do modal de
 * resultado.
 *
 * @param level Nível CEFR do exame.
 * @param result Resultado já calculado, serializável em JSON.
 */
export function markExamResultPending(level: string, result: unknown): void {
  try {
    sessionStorage.setItem(
      `${EXAM_RESULT_PENDING_PREFIX}${level}`,
      JSON.stringify(result),
    );
  } catch {
    // Sem sessionStorage, um refresh no modal de resultado leva ao dashboard.
  }
}

/**
 * Apaga o resultado pendente do exame.
 *
 * @param level Nível CEFR do exame.
 */
export function clearExamResultPending(level: string): void {
  try {
    sessionStorage.removeItem(`${EXAM_RESULT_PENDING_PREFIX}${level}`);
  } catch {
    // sessionStorage indisponível: não há resultado para apagar.
  }
}

/**
 * Lê o resultado pendente do exame.
 *
 * @param level Nível CEFR do exame.
 * @returns O resultado guardado, ou null quando não existe ou não pode ser lido.
 */
export function getExamResultPending<T = unknown>(level: string): T | null {
  try {
    const raw = sessionStorage.getItem(`${EXAM_RESULT_PENDING_PREFIX}${level}`);
    return raw ? (JSON.parse(raw) as T) : null;
  } catch {
    return null;
  }
}

/* ─── PROGRESS CHECK ────────────────────────────────────────────────────── */

/** Prefixo da chave de sessão iniciada do Progress Check; a chave termina no código da unidade. */
const PROGRESS_CHECK_SESSION_STARTED_PREFIX =
  "anglobot_progress_check_session_started_";

/**
 * Marca que existe uma sessão de Progress Check real para a unidade.
 *
 * @param unitCode Código da unidade.
 */
export function markProgressCheckSessionStarted(unitCode: string): void {
  try {
    sessionStorage.setItem(`${PROGRESS_CHECK_SESSION_STARTED_PREFIX}${unitCode}`, "1");
  } catch {
    // Sem sessionStorage, um refresh antes do primeiro "I'm ready" também
    // leva ao dashboard.
  }
}

/**
 * Apaga a marca de sessão de Progress Check iniciada.
 *
 * @param unitCode Código da unidade.
 */
export function clearProgressCheckSessionStarted(unitCode: string): void {
  try {
    sessionStorage.removeItem(`${PROGRESS_CHECK_SESSION_STARTED_PREFIX}${unitCode}`);
  } catch {
    // sessionStorage indisponível: não há marca para apagar.
  }
}

/**
 * Indica se existe uma sessão de Progress Check real para a unidade.
 *
 * @param unitCode Código da unidade.
 * @returns true quando a marca existe ou quando o sessionStorage não pode
 *   ser lido (nesse caso prevalece a redirecção para o dashboard).
 */
export function hasProgressCheckSessionStarted(unitCode: string): boolean {
  try {
    return (
      sessionStorage.getItem(`${PROGRESS_CHECK_SESSION_STARTED_PREFIX}${unitCode}`) === "1"
    );
  } catch {
    return true;
  }
}

/** Prefixo da chave do resultado pendente do Progress Check; a chave termina no código da unidade. */
const PROGRESS_CHECK_RESULT_PENDING_PREFIX =
  "anglobot_progress_check_result_pending_";

/**
 * Guarda o resultado final do Progress Check até o aluno sair do modal de
 * resultado.
 *
 * @param unitCode Código da unidade.
 * @param result Resultado já calculado, serializável em JSON.
 */
export function markProgressCheckResultPending(
  unitCode: string,
  result: unknown,
): void {
  try {
    sessionStorage.setItem(
      `${PROGRESS_CHECK_RESULT_PENDING_PREFIX}${unitCode}`,
      JSON.stringify(result),
    );
  } catch {
    // Sem sessionStorage, um refresh no modal de resultado leva ao dashboard.
  }
}

/**
 * Apaga o resultado pendente do Progress Check.
 *
 * @param unitCode Código da unidade.
 */
export function clearProgressCheckResultPending(unitCode: string): void {
  try {
    sessionStorage.removeItem(`${PROGRESS_CHECK_RESULT_PENDING_PREFIX}${unitCode}`);
  } catch {
    // sessionStorage indisponível: não há resultado para apagar.
  }
}

/**
 * Lê o resultado pendente do Progress Check.
 *
 * @param unitCode Código da unidade.
 * @returns O resultado guardado, ou null quando não existe ou não pode ser lido.
 */
export function getProgressCheckResultPending<T = unknown>(
  unitCode: string,
): T | null {
  try {
    const raw = sessionStorage.getItem(
      `${PROGRESS_CHECK_RESULT_PENDING_PREFIX}${unitCode}`,
    );
    return raw ? (JSON.parse(raw) as T) : null;
  } catch {
    return null;
  }
}
