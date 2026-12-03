/**
 * src/lib/onboardingLock.ts
 *
 * Marca de "onboarding a decorrer neste browser", para dois separadores não
 * fazerem o mesmo onboarding em paralelo (PublicRoute.tsx e
 * pages/onboarding/OnboardingLayout.tsx mostram o aviso de conflito).
 *
 * A marca tem dono e validade. O dono é um identificador deste separador,
 * guardado no sessionStorage (isolado por separador); a validade é a data do
 * último batimento, escrito no localStorage (partilhado entre separadores)
 * enquanto o onboarding está montado. Sem batimento durante STALE_MS a marca
 * deixa de contar. É a validade que impede a marca de ficar presa quando um
 * separador é fechado a meio do onboarding: sem ela, qualquer conta nova nesse
 * browser passaria a ver o aviso de conflito em vez da página de autenticação.
 */

/** Chave do localStorage onde a marca vive (partilhada entre separadores). */
const KEY = "anglobot_onboarding_active";
/** Chave do sessionStorage com o identificador deste separador. */
const TAB_KEY = "anglobot_tab_id";

/** Tempo sem batimento a partir do qual a marca é ignorada. */
export const STALE_MS = 15_000;
/** Intervalo entre batimentos enquanto o onboarding está aberto. */
export const HEARTBEAT_MS = 5_000;

/** A marca, tal como é guardada em JSON. */
interface Lock {
  /** Identificador do separador dono da marca. */
  tab: string;
  /** Momento do último batimento, em milissegundos. */
  at: number;
}

/** Identificador deste separador, criado na primeira utilização. */
function tabId(): string {
  try {
    const existing = sessionStorage.getItem(TAB_KEY);
    if (existing) return existing;
    const created = `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
    sessionStorage.setItem(TAB_KEY, created);
    return created;
  } catch {
    // Sem sessionStorage não há forma de distinguir separadores: sem dono,
    // nenhuma marca é atribuída a este separador e o conflito nunca é
    // mostrado, o que é preferível a trancar quem não devia ser trancado.
    return "";
  }
}

/** Lê a marca do localStorage, ou null se não existir ou não for legível. */
function readLock(): Lock | null {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<Lock>;
    if (typeof parsed?.tab !== "string" || typeof parsed?.at !== "number") return null;
    return { tab: parsed.tab, at: parsed.at };
  } catch {
    // Valor antigo ("1") ou ilegível: não conta como marca de ninguém.
    return null;
  }
}

/** Escreve (ou renova) a marca deste separador. */
export function markOnboardingActive(): void {
  const tab = tabId();
  if (!tab) return;
  try {
    localStorage.setItem(KEY, JSON.stringify({ tab, at: Date.now() } satisfies Lock));
  } catch {
    /* silent — sem localStorage não há aviso de conflito */
  }
}

/** Apaga a marca, se for deste separador. */
export function releaseOnboardingActive(): void {
  const lock = readLock();
  if (lock && lock.tab !== tabId()) return;
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* silent */
  }
}

/**
 * Há um onboarding a decorrer noutro separador?
 *
 * Só quando existe marca, o dono não é este separador e o último batimento é
 * recente. Uma marca sem batimento há mais de STALE_MS pertence a um
 * separador que já fechou e é apagada aqui.
 */
export function onboardingActiveElsewhere(): boolean {
  const lock = readLock();
  if (!lock) return false;
  if (lock.tab === tabId()) return false;
  if (Date.now() - lock.at > STALE_MS) {
    try {
      localStorage.removeItem(KEY);
    } catch {
      /* silent */
    }
    return false;
  }
  return true;
}

/**
 * Mantém a marca deste separador enquanto o onboarding está aberto.
 *
 * @returns Função que pára os batimentos e liberta a marca.
 */
export function holdOnboardingActive(): () => void {
  markOnboardingActive();
  const timer = setInterval(markOnboardingActive, HEARTBEAT_MS);
  return () => {
    clearInterval(timer);
    releaseOnboardingActive();
  };
}
