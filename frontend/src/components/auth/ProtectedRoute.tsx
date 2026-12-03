/**
 * src/components/auth/ProtectedRoute.tsx
 *
 * A guarda das rotas que exigem sessão iniciada. Sem sessão manda para o
 * login; com sessão mas com o onboarding por terminar manda para o
 * onboarding. A resposta do servidor sobre o onboarding fica em cache no
 * sessionStorage, para não ser pedida a cada mudança de rota.
 *
 * Trata também do aviso do browser antes de sair, mas só nas rotas onde há
 * trabalho em curso (lib/inProgressRoute.ts) e nunca quando o logout partiu do
 * próprio aluno (lib/intentionalLogout.ts).
 */
import { apiFetch } from "../../lib/api";
import { useEffect, useState } from "react";
import { Navigate, Outlet, useLocation } from "react-router-dom";
import { _intentionalLogout } from "../../lib/intentionalLogout";
import { useAuth } from "@/hooks/auth/useAuth";
import { RouteLoader } from "../common/RouteLoader";
import { isInProgressRoute } from "../../lib/inProgressRoute";
import {
  readOnboardingCompleted,
  writeOnboardingCompleted,
} from "../../lib/onboardingCache";

// Rotas que não requerem onboarding completo
const ONBOARDING_PATHS = ["/onboarding", "/onboarding/placement"];

/**
 * Desenha as rotas protegidas quando há sessão e o onboarding está concluído.
 * Sem sessão manda para o login; com o onboarding por terminar manda para o
 * onboarding. Enquanto está a decidir, não desenha nada.
 */
const ProtectedRoute = () => {
  const { isAuthenticated, isLoading, accessToken, refreshAccessToken } =
    useAuth();
  const location = useLocation();

  const [checking, setChecking] = useState(true);
  const [onboardingCompleted, setOnboardingCompleted] = useState<
    boolean | null
  >(null);

  // ── beforeunload — só nas rotas "em progresso" (lib/inProgressRoute.ts) ──
  // O caminho é lido do browser no momento em que o evento dispara, e não do
  // React Router: o free talk aberto pelo cartão do Practice escreve o seu URL
  // com `history.pushState`, que o React Router não vê, e o `useLocation`
  // ficaria parado em `/dashboard/practice` — sem aviso, a conversa
  // desaparecia com um refresh. Por isso o ouvinte está sempre registado e é a
  // condição, dentro dele, que decide.
  useEffect(() => {
    const handleBeforeUnload = (e: BeforeUnloadEvent) => {
      // Não interceptar se o logout foi intencional — evita diálogo nativo do browser
      if (_intentionalLogout) return;
      // Não interceptar fora de rotas com progresso não guardado
      if (!isInProgressRoute(window.location.pathname)) return;
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => window.removeEventListener("beforeunload", handleBeforeUnload);
  }, []);

  // ── Verificar onboarding — uma vez por sessão de browser ──────────────────
  // O resultado é cacheado em sessionStorage para não repetir o pedido em cada
  // navegação; o cache desaparece quando a tab fecha e é limpo no logout
  // (o AuthContext.logout faz sessionStorage.clear()).
  useEffect(() => {
    // Lógica dentro de uma função definida no effect e chamada de seguida
    // (evita setState no corpo literal do effect).
    const run = () => {
      if (isLoading || !isAuthenticated) {
        setChecking(false);
        return;
      }

      // Rotas de onboarding não precisam de verificar onboarding_completed
      const isOnboardingPath = ONBOARDING_PATHS.some((p) =>
        location.pathname.startsWith(p),
      );
      if (isOnboardingPath) {
        setOnboardingCompleted(true);
        setChecking(false);
        return;
      }

      // Usar cache se disponível — evita fetch em cada mudança de rota, e
      // logo a seguir a um login, onde o AuthHome já escreveu nela o que o
      // servidor respondeu (lib/onboardingCache.ts).
      const cached = readOnboardingCompleted();
      if (cached !== null) {
        setOnboardingCompleted(cached);
        setChecking(false);
        return;
      }

      // Sem cache — fazer fetch uma vez e guardar
      const check = async () => {
        try {
          // O token que já está em memória serve; só sem nenhum é que se
          // pede um novo, como no PublicRoute.tsx. Renovar aqui um token
          // acabado de emitir faria rodar o cookie de refresh
          // (ROTATE_REFRESH_TOKENS) sem necessidade.
          const token = accessToken ?? (await refreshAccessToken());
          if (!token) {
            setChecking(false);
            return;
          }

          const res = await apiFetch("/api/auth/me/", { token });
          if (!res.ok) {
            setChecking(false);
            return;
          }

          const data = await res.json();
          const completed = data.onboarding_completed === true;
          writeOnboardingCompleted(completed);
          setOnboardingCompleted(completed);
        } catch {
          setOnboardingCompleted(false);
        } finally {
          setChecking(false);
        }
      };

      check();
    };

    run();
    // Intencionalmente sem location.pathname nas deps — só verificar uma vez
    // por sessão, não em cada navegação.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isLoading, isAuthenticated, accessToken, refreshAccessToken]);

  if (isLoading || checking) return <RouteLoader />;

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (onboardingCompleted === false) {
    return <Navigate to="/onboarding" replace />;
  }

  return <Outlet />;
};

export default ProtectedRoute;
