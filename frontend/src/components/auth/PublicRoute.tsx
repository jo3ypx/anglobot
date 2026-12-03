/**
 * src/components/auth/PublicRoute.tsx
 *
 * A guarda das rotas de autenticação (login, registo, recuperação). Com sessão
 * já iniciada, manda o aluno para o destino certo em vez de lhe mostrar o
 * formulário.
 *
 * A excepção é o conflito entre separadores: se houver um onboarding a decorrer
 * noutro separador (lib/onboardingLock.ts), não redirecciona e mostra um aviso.
 * A marca do separador vive no sessionStorage, que é isolado por separador, por
 * isso este não a tem e ficaria preso num ciclo de redireccionamentos.
 *
 * A outra excepção é o login acabado de fazer (lib/loginTransition.ts): nessa
 * janela quem navega é a página de autenticação, depois de mostrar o modal de
 * login bem-sucedido. Se esta guarda também navegasse, a mais rápida das duas
 * ganhava e o modal saía do ecrã antes do tempo.
 */
import { apiFetch } from "../../lib/api";
import { isLoginTransitionActive } from "../../lib/loginTransition";
import { onboardingActiveElsewhere } from "../../lib/onboardingLock";
import { hasSessionHint } from "../../lib/sessionHint";
import { useEffect, useState } from "react";
import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "@/hooks/auth/useAuth";
import { RouteLoader } from "../common/RouteLoader";
import { useTranslation } from "../../hooks/i18n/useTranslation";

/**
 * Rotas públicas (login, register, etc.) — se o utilizador já estiver
 * autenticado, redireciona para o destino correcto em vez de mostrar o form.
 *
 * Conflito de sessão entre tabs:
 * Se o utilizador está a fazer o onboarding noutro tab
 * (marca deste separador em lib/onboardingLock.ts), não redireciona —
 * o sessionStorage é isolado por tab, por isso este tab não tem a flag
 * e ficaria preso num loop. Mostramos um aviso em vez de redirecionar.
 */
const PublicRoute = () => {
  const { isAuthenticated, isLoading, accessToken, refreshAccessToken } =
    useAuth();
  const { t } = useTranslation();

  /** Ainda a decidir o destino; enquanto é true a guarda não desenha nada. */
  const [checking, setChecking] = useState(true);
  /** Rota para onde redireccionar, ou null para deixar passar o formulário. */
  const [destination, setDestination] = useState<string | null>(null);
  /** Há um onboarding a decorrer noutro separador: mostra o aviso. */
  const [onboardingConflict, setOnboardingConflict] = useState(false);

  useEffect(() => {
    // Lógica dentro de uma função definida no effect e chamada de seguida
    // (evita setState no corpo literal do effect).
    const run = () => {
      if (isLoading) return;

      if (!isAuthenticated) {
        setChecking(false);
        return;
      }

      // Login acabado de fazer: a navegação é da página de autenticação, que
      // ainda está a mostrar o modal de login bem-sucedido. Aqui não se
      // redirecciona nem se pede nada ao servidor.
      if (isLoginTransitionActive()) {
        setChecking(false);
        return;
      }

      const check = async () => {
        try {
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

          // Segunda verificação do travão, agora que o pedido voltou. A
          // primeira é síncrona e deixa passar o caso em que o login é aceite
          // **enquanto** este pedido corre: o `check` partiu com o travão
          // desligado e, sem isto, decidia um destino que a página de
          // autenticação já está a decidir. O resultado eram duas navegações
          // para /onboarding, uma antes e outra depois de o AuthHome escrever
          // o cache (lib/loginTransition.ts, lib/onboardingCache.ts).
          if (isLoginTransitionActive()) {
            setChecking(false);
            return;
          }

          if (data.onboarding_completed) {
            setDestination("/dashboard/lessons");
          } else {
            // Onboarding a decorrer noutro separador: marca com dono e
            // validade (lib/onboardingLock.ts), que expira se esse separador
            // fechar — este ecrã nunca fica a trancar a autenticação.
            if (onboardingActiveElsewhere()) {
              // Onboarding activo noutro tab — mostra aviso
              setOnboardingConflict(true);
            } else {
              // Sem conflito — redireciona para onboarding
              setDestination("/onboarding");
            }
          }
        } catch {
          setDestination("/dashboard/lessons");
        } finally {
          setChecking(false);
        }
      };

      check();
    };

    run();
  }, [isLoading, isAuthenticated, accessToken, refreshAccessToken]);

  if (isLoading || checking) {
    // Sem sessão alguma vez iniciada neste browser (lib/sessionHint.ts) não
    // há destino a calcular, e o formulário é desenhado sem esperar pela
    // renovação. A marca só decide o momento do desenho: se ela faltar com o
    // cookie ainda válido, a renovação chega na mesma e o redireccionamento
    // abaixo acontece.
    if (!hasSessionHint()) return <Outlet />;
    return <RouteLoader />;
  }

  if (isAuthenticated && onboardingConflict) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0a0a0a] p-6">
        <div className="w-full max-w-lg p-12 relative z-10 rounded-[3rem] border border-white/10 bg-white/5 backdrop-blur-xl shadow-2xl text-center space-y-6">
          <div className="text-5xl">⚠️</div>
          <h1 className="brand-heading">
            {t("onboardingConflictTitle")}
          </h1>
          <p className="auth-microcopy">
            {t("onboardingConflictBody")}
          </p>
        </div>
      </div>
    );
  }

  if (isAuthenticated && destination) {
    return <Navigate to={destination} replace />;
  }

  return <Outlet />;
};

export default PublicRoute;
