/**
 * src/lib/activityLock.ts
 *
 * Metade do ferrolho de actividade: a que trava dois separadores **do mesmo
 * browser**. A outra metade é do servidor (`/api/activity/claim/`), e trava a
 * mesma conta em dispositivos diferentes.
 *
 * As duas são precisas, e por razões diferentes. A do servidor é a que conta
 * quando o aluno abre a app no portátil e no telemóvel; mas ela só responde
 * depois de uma ida à rede, e no mesmo browser a resposta tem de ser imediata —
 * dois separadores do mesmo computador chegam ao mesmo tempo. A do browser
 * responde sem rede e corta logo; a do servidor confirma a seguir.
 *
 * A mecânica é a do `lib/onboardingLock.ts`, com um campo a mais: **qual** a
 * actividade aberta, para o aviso poder dizer de que se trata em vez de uma
 * frase genérica. O dono é um identificador deste separador, guardado no
 * sessionStorage (isolado por separador); a validade é a data do último
 * batimento, escrita no localStorage (partilhado). Sem batimento durante
 * STALE_MS a marca deixa de contar — é o que impede o ferrolho de ficar preso
 * quando um separador é fechado a meio de uma lição.
 *
 * Não há tomada de posse: um segundo separador não expulsa o primeiro. Dar-lhe
 * essa possibilidade era deixá-lo matar um exame a meio, que é o que isto
 * existe para evitar.
 */

/** Chave do localStorage onde a marca vive (partilhada entre separadores). */
const KEY = "anglobot_activity_lock";
/** Chave do sessionStorage com o identificador deste separador. */
const TAB_KEY = "anglobot_tab_id";

/** Tempo sem batimento a partir do qual a marca é ignorada. */
export const STALE_MS = 15_000;
/** Intervalo entre batimentos enquanto a actividade está aberta. */
export const HEARTBEAT_MS = 5_000;

/**
 * As actividades que não podem correr duas ao mesmo tempo. São os `purpose`
 * do ChatInterface, e as mesmas escolhas do modelo do servidor
 * (api/models/system/activity_lock.py).
 */
export type ActivityKind =
  | "lesson"
  | "progress_check"
  | "level_exam"
  | "free-talk"
  | "practice-bank";

/** A marca, tal como é guardada em JSON. */
interface Lock {
  /** Identificador do separador dono da marca. */
  tab: string;
  /** A actividade que ele tem aberta. */
  activity: ActivityKind;
  /** Momento do último batimento, em milissegundos. */
  at: number;
}

/**
 * Identificador deste separador, criado na primeira utilização.
 *
 * É a mesma chave do ferrolho da configuração inicial: um separador é um
 * separador, e dois identificadores para o mesmo separador só davam duas
 * respostas diferentes à mesma pergunta.
 */
export function tabId(): string {
  try {
    const existing = sessionStorage.getItem(TAB_KEY);
    if (existing) return existing;
    const created = `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
    sessionStorage.setItem(TAB_KEY, created);
    return created;
  } catch {
    // Sem sessionStorage não há forma de distinguir separadores: sem dono,
    // nenhuma marca é deste separador e o conflito nunca é mostrado, o que é
    // preferível a trancar quem não devia ser trancado. O ferrolho do
    // servidor continua a valer.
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
    if (typeof parsed?.activity !== "string") return null;
    return { tab: parsed.tab, activity: parsed.activity as ActivityKind, at: parsed.at };
  } catch {
    return null;
  }
}

/** Escreve (ou renova) a marca deste separador. */
function writeLock(activity: ActivityKind): void {
  const tab = tabId();
  if (!tab) return;
  try {
    localStorage.setItem(KEY, JSON.stringify({ tab, activity, at: Date.now() } satisfies Lock));
  } catch {
    /* silent — sem localStorage o ferrolho do servidor continua a valer */
  }
}

/** Apaga a marca, se for deste separador. */
function clearLock(): void {
  const lock = readLock();
  if (lock && lock.tab !== tabId()) return;
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* silent */
  }
}

/**
 * A actividade que outro separador deste browser tem aberta, ou null.
 *
 * Só conta quando existe marca, o dono não é este separador e o último
 * batimento é recente. Uma marca parada há mais de STALE_MS pertence a um
 * separador que já fechou e é apagada aqui.
 */
export function activityOpenElsewhere(): ActivityKind | null {
  const lock = readLock();
  if (!lock) return null;
  if (lock.tab === tabId()) return null;
  if (Date.now() - lock.at > STALE_MS) {
    try {
      localStorage.removeItem(KEY);
    } catch {
      /* silent */
    }
    return null;
  }
  return lock.activity;
}

/**
 * Marca esta actividade como aberta neste separador e mantém o batimento.
 *
 * Quem chama já perguntou pelo `activityOpenElsewhere`: isto escreve, não
 * decide.
 *
 * @returns Função que pára os batimentos e liberta a marca.
 */
export function holdActivity(activity: ActivityKind): () => void {
  writeLock(activity);
  const timer = setInterval(() => writeLock(activity), HEARTBEAT_MS);
  return () => {
    clearInterval(timer);
    clearLock();
  };
}
