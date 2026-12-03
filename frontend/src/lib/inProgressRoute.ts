/**
 * src/lib/inProgressRoute.ts
 *
 * As rotas onde o browser avisa antes de sair ou recarregar (o `beforeunload`
 * de components/auth/ProtectedRoute.tsx).
 */

/**
 * Prefixos das rotas onde um refresh perde trabalho não guardado: as lições,
 * os progress checks, os exames, o free talk (`/practice/free-talk`) e a aula
 * de exercícios do Practice (`/practice/:skill/exercises`) perdem o que está
 * em curso. As restantes páginas do Practice no dashboard ficam de fora porque
 * recarregam do servidor; o resto da app também.
 *
 * Em `/onboarding` perde-se coisa diferente consoante o ponto: nos cinco
 * passos, as escolhas vivem em memória (OnboardingContext) e vão-se todas;
 * confirmados os interesses, passam para o sessionStorage e sobrevivem, e o
 * que o refresh perde daí em diante são as respostas do teste de nivelamento,
 * que recomeça pela explicação.
 *
 * `/dashboard/practice/free-talk` está na lista à parte: é o mesmo free talk,
 * aberto pelo cartão *Chat Freely* por cima da grelha, e a conversa perde-se
 * na mesma. Esse URL é escrito com `history.pushState` (Practice.tsx), por
 * isso quem chama esta função tem de lhe passar o caminho real do browser e
 * não o do React Router, que fica parado em `/dashboard/practice`.
 */
export const IN_PROGRESS_PATH_PREFIXES = [
  "/onboarding",
  "/lesson/",
  "/progress-check/",
  "/level-exam/",
  "/practice/",
  "/dashboard/practice/free-talk",
];

/** true se o caminho começar por um dos prefixos acima. */
export function isInProgressRoute(pathname: string): boolean {
  return IN_PROGRESS_PATH_PREFIXES.some((prefix) =>
    pathname.startsWith(prefix),
  );
}
