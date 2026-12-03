/**
 * src/lib/pageChunks.ts
 *
 * Os `import()` das páginas que o App.tsx carrega com `lazy`, num sítio só,
 * para poderem ser pedidos antes de serem precisos.
 *
 * Cada página é um pedaço à parte: a primeira vez que se entra nela, o browser
 * tem de o ir buscar, e até ele chegar o React suspende. `prefetchDashboard`
 * pede os pedaços das páginas vizinhas enquanto o browser está parado, de modo
 * a que a navegação seguinte já os encontre em cache.
 *
 * Um `import()` repetido devolve o módulo já carregado, por isso pedir aqui não
 * duplica o trabalho do `lazy`.
 */

/**
 * O pedaço dos textos da aplicação, partilhado por todas as páginas. Parte com
 * o arranque e não com a primeira navegação, que de outro modo esperava por ele
 * além do pedaço da própria página.
 */
export const loadAppTexts = () => import("../i18n/appTranslations");
void loadAppTexts();

export const loadDashboard = () => import("../pages/dashboard/Dashboard");
export const loadLessons = () => import("../pages/dashboard/Lessons");
export const loadProfile = () => import("../pages/dashboard/Profile");
export const loadPractice = () => import("../pages/dashboard/practice/Practice");
export const loadWordOfTheDay = () => import("../pages/dashboard/practice/WordOfTheDay");
export const loadSaved = () => import("../pages/dashboard/practice/Saved");
export const loadSuggestions = () => import("../pages/dashboard/practice/Suggestions");
export const loadPracticeSkill = () => import("../pages/dashboard/practice/PracticeSkill");
export const loadChatInterface = () => import("../components/chat/ChatInterface");
/**
 * A porta de entrada das conversas. Vai por aqui, e não por um `import`
 * normal do App.tsx, porque usa o `ChatBlockedModal` e com ele chaves de
 * trás da autenticação (tests/i18nBoundary.test.ts).
 */
export const loadChatEntryGate = () => import("../components/chat/ChatEntryGate");

/** `requestIdleCallback`, quando o browser o tem. */
interface IdleWindow {
  requestIdleCallback?: (callback: () => void, options?: { timeout: number }) => number;
}

/**
 * Pede, com o browser parado, os pedaços das páginas a que se chega a partir do
 * dashboard: os três separadores da barra lateral, as páginas dos cartões do
 * Practice e o chat, que é o maior de todos e o que se nota mais a chegar.
 *
 * Uma falha é ignorada: isto é adiantamento de trabalho, e a página volta a
 * pedir o pedaço quando for aberta a sério.
 */
export function prefetchDashboard(): void {
  const loaders = [
    loadLessons,
    loadPractice,
    loadProfile,
    loadChatInterface,
    loadSuggestions,
    loadWordOfTheDay,
    loadSaved,
    loadPracticeSkill,
  ];
  const run = () => {
    for (const load of loaders) void load().catch(() => undefined);
  };
  const idle = (window as Window & IdleWindow).requestIdleCallback;
  if (idle) idle(run, { timeout: 4000 });
  else window.setTimeout(run, 2000);
}
