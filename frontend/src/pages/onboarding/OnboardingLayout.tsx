/**
 * src/pages/onboarding/OnboardingLayout.tsx
 *
 * A moldura comum aos cinco passos do onboarding: o fundo, a barra de
 * progresso e o Outlet onde cada passo entra. Monta o OnboardingProvider, que
 * guarda em memória o que o aluno vai escolhendo até ao fim.
 *
 * Também trata do passo de activação da verificação em dois passos, do aviso
 * de onboarding a decorrer noutro separador, e prende o botão back à página
 * enquanto o onboarding estiver aberto.
 */
import { apiFetch } from "../../lib/api";
import { onboardingActiveElsewhere } from "../../lib/onboardingLock";
import React, { Suspense, useEffect, useRef, useState } from "react";
import { Outlet, Navigate, useLocation, useNavigate } from "react-router-dom";
import MeshBackground from "../../components/common/MeshBackground";
import OnboardingProgressBar from "../../components/onboarding/OnboardingProgressBar";
import { OnboardingProvider } from "../../context/OnboardingContext";
import { useOnboarding } from "@/hooks/onboarding/useOnboarding";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { useAuth } from "@/hooks/auth/useAuth";
import { Modal } from "../../components/common/Modal";
import { RouteLoader } from "../../components/common/RouteLoader";
import { TwoFactorSetupStep } from "./TwoFactorSetupStep";
import { Loader2 } from "lucide-react";
import { useBackBlocked } from "../../lib/historyBuffer";
import { LanguageSelector } from "../auth/LanguageSelector";
import { getInitialAuthLanguage } from "../auth/authLanguageStorage";
import { translateTo } from "../../i18n/translate";
import type { RawLanguageChoice, SupportedLanguage } from "../../i18n/language";

/**
 * Intervalo com que o aviso de conflito volta a perguntar se o outro
 * separador ainda lá está. Mais curto do que o STALE_MS do
 * `onboardingLock.ts`, para a saída acontecer pouco depois de a marca caducar.
 */
const CONFLICT_RECHECK_MS = 3_000;

/* ─── MOLDURA INTERIOR ──────────────────────────────────────────────────────── */

/** A moldura dos passos: o fundo, o Outlet do passo e o modal de dados perdidos. */
const OnboardingInner: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { data } = useOnboarding();
  const { t } = useTranslation();
  // Fora da primeira página e sem língua nativa em memória (por exemplo, depois
  // de um refresh), os dados do onboarding perderam-se: mostra o modal de dados
  // perdidos em vez do de boas-vindas.
  //
  // O caminho vem do router (`useLocation`) e não de `window.location`: numa
  // saída do onboarding o endereço do browser já mudou antes de este
  // componente desmontar, e ler dali dava um caminho de fora do onboarding,
  // que nunca é o primeiro passo — o modal de dados perdidos aparecia por um
  // instante em cima de um onboarding que estava a ser abandonado.
  const dataWasLost = (() => {
    const path = location.pathname;
    const isFirstStep =
      path.endsWith("native-language") || path.endsWith("onboarding");
    return !isFirstStep && !data.nativeLanguage;
  })();
  const [showLostModal, setShowLostModal] = useState(dataWasLost);
  const [showWelcomeModal, setShowWelcomeModal] = useState(!dataWasLost);

  // A língua deste modal, e só dele. O modal aparece antes do passo onde o
  // aluno escolhe a língua, e a conta ainda tem `ui_language` a null, por isso
  // o texto sairia em inglês a quem ainda não teve como pedir outra coisa.
  //
  // A escolha **não** passa pelos setters de `i18n/language.ts`: a língua
  // activa do onboarding é fixada em inglês pelo passo que está por trás deste
  // modal (pages/onboarding/NativeLanguage.tsx), de propósito, e ela ganha à do
  // perfil no `getActiveLanguage`. O modal traduz-se a si próprio com o
  // `translateTo`, que recebe a língua, e o ecrã por baixo fica como está.
  //
  // O valor inicial é o do selector das páginas de autenticação, guardado em
  // localStorage: quem escolheu português no login não volta ao inglês aqui.
  const [displayLang, setDisplayLang] = useState<RawLanguageChoice>(getInitialAuthLanguage);
  // "en" não é uma língua da interface: a variante (en-GB/en-US) só se conhece
  // depois do onboarding, e aqui o inglês britânico é o que as chaves trazem.
  const welcomeLang: SupportedLanguage = displayLang === "en" ? "en-GB" : displayLang;
  const tw = (key: string) => translateTo(welcomeLang, key);

  // Back button no onboarding é gerido pelo GlobalBackBlocker em App.tsx
  // que exclui /onboarding/ e bloqueia o back sem conflitos.
  // beforeunload gerido globalmente no ProtectedRoute.

  const handleRestart = () => {
    setShowLostModal(false);
    setShowWelcomeModal(true);
    navigate("/onboarding/native-language", { replace: true });
  };

  return (
    <>
      {/* ─── MODAL DE BOAS-VINDAS ────────────────────────────────────────── */}
      <Modal
        isOpen={showWelcomeModal}
        closeOnOverlayClick={false}
        onClose={() => setShowWelcomeModal(false)}
        labelledBy="welcome-modal-title"
      >
        <div className="centered-block-lg">
          {/* Encostado à direita, na sua própria linha e acima de tudo o
              resto: é um comando da moldura e não conteúdo do modal, e assim a
              lista que ele abre cai sobre o texto e não sobre o ícone. */}
          <div className="flex w-full justify-end">
            <LanguageSelector value={displayLang} onChange={setDisplayLang} />
          </div>
          <div className="w-16 h-16 bg-indigo-500/20 rounded-4xl flex items-center justify-center border border-indigo-500/30 text-3xl">
            👋
          </div>
          <div className="space-y-2">
            <h2
              id="welcome-modal-title"
              className="section-title"
            >
              {tw("onboardingWelcomeTitle")}
            </h2>
          </div>
          <ul className="text-left space-y-3 w-full">
            <li className="onboarding-bullet-line">
              <span className="text-indigo-300 mt-0.5 shrink-0">•</span>
              {tw("onboardingWelcomePoint1")}
            </li>
            <li className="onboarding-bullet-line">
              <span className="text-indigo-300 mt-0.5 shrink-0">•</span>
              {tw("onboardingWelcomePoint2")}
            </li>
            <li className="onboarding-bullet-line">
              <span className="text-indigo-300 mt-0.5 shrink-0">•</span>
              {tw("onboardingWelcomePoint3")}
            </li>
          </ul>
          <button
            onClick={() => setShowWelcomeModal(false)}
            className="min-h-11 min-w-11 cta-btn-primary mt-2"
          >
            {tw("onboardingWelcomeCta")}
          </button>
        </div>
      </Modal>

      <Modal isOpen={showLostModal} labelledBy="lost-data-modal-title">
        <div className="centered-block-lg">
          <div className="icon-badge-lg-red text-3xl">
            ⚠️
          </div>
          <div className="space-y-2">
            <p
              id="lost-data-modal-title"
              className="leading-relaxed text-white font-bold text-base"
            >
              {t("dataLost")}
            </p>
          </div>
          <button
            onClick={handleRestart}
            className="min-h-11 min-w-11 cta-btn-primary mt-2"
          >
            {t("restart")}
          </button>
        </div>
      </Modal>

      <MeshBackground>
        <div className="app-shell">
          <main id="conteudo" className="flex-1 relative overflow-hidden p-3">
            {/* Moldura à volta da página, igual à do dashboard. */}
            <div className="h-full border border-white/10 rounded-2xl overflow-hidden">
              <div className="app-shell-content custom-scrollbar h-full">
                <div className="max-w-5xl mx-auto w-full">
                  <OnboardingProgressBar />
                  {/* Fronteira própria dos passos, por dentro do
                      OnboardingProvider. Cada passo é um pedaço de código à
                      parte, e a fronteira do App.tsx está acima das rotas: sem
                      esta, a espera pelo pedaço do passo seguinte derruba os
                      efeitos de tudo o que está acima — a guarda das rotas, o
                      portão e o provider — e as escolhas já feitas iam com
                      eles. Aqui a espera fica contida no sítio do passo, e o
                      fundo e a barra de progresso não saem do ecrã. */}
                  <div className="w-full">
                    <Suspense fallback={<StepLoader />}>
                      <Outlet />
                    </Suspense>
                  </div>
                </div>
              </div>
            </div>
          </main>
        </div>
      </MeshBackground>
    </>
  );
};

/**
 * O que ocupa o lugar de um passo enquanto o pedaço de código dele chega. É o
 * mesmo indicador do RouteLoader, mas sem fundo e sem posição fixa: aqui a
 * moldura do onboarding já está desenhada à volta.
 */
const StepLoader: React.FC = () => (
  <div className="flex min-h-80 items-center justify-center">
    <Loader2 size={40} aria-hidden="true" className="animate-spin text-indigo-300" />
  </div>
);

/* ─── PORTÃO DA VERIFICAÇÃO DE EMAIL ────────────────────────────────────────── */

/** O portão: só deixa entrar no onboarding com o email verificado. */
const OnboardingGate: React.FC = () => {
  const { accessToken, refreshAccessToken, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();
  const { t } = useTranslation();

  const [checking, setChecking] = useState(true);
  const [verified, setVerified] = useState<boolean | null>(null);
  const [onboardingConflict, setOnboardingConflict] = useState(false);
  // Configuração já terminada: sai-se com <Navigate/>, sem desenhar nada do
  // onboarding pelo caminho.
  const [alreadyCompleted, setAlreadyCompleted] = useState(false);
  // 2FA pedida no registo e ainda não activa: o passo de activação vem
  // antes do onboarding (pages/onboarding/TwoFactorSetupStep.tsx).
  const [twoFactorPending, setTwoFactorPending] = useState(false);
  // O portão decide uma vez. Um `accessToken` novo — a renovação de 60 em 60
  // segundos, ou qualquer pedido que peça um token — não pode voltar a
  // decidir: a meio da activação da verificação em dois passos, a conta já
  // tem `two_factor_enabled` e uma segunda decisão desmontava o ecrã dos
  // códigos de recuperação, que é a única vez que eles aparecem em claro.
  const decidedRef = useRef(false);
  // Nos ecrãs que substituem o passo (conflito, email por verificar, 2FA) o
  // back do browser saía da página sem a aplicação ter decidido nada.
  useBackBlocked(onboardingConflict || verified === false);

  useEffect(() => {
    if (authLoading) return;
    if (decidedRef.current) return;
    decidedRef.current = true;

    const check = async () => {
      try {
        const token = accessToken ?? (await refreshAccessToken());
        if (!token) {
          setVerified(false);
          setChecking(false);
          return;
        }

        const res = await apiFetch("/api/auth/me/", { token });
        if (!res.ok) {
          setVerified(false);
          setChecking(false);
          return;
        }

        const data = await res.json();
        setVerified(data.email_verified === true);
        setTwoFactorPending(
          data.two_factor_requested === true && data.two_factor_enabled !== true,
        );

        if (data.email_verified && data.onboarding_completed) {
          setAlreadyCompleted(true);
          return;
        }

        // Conflito de sessão: onboarding a decorrer noutro separador
        if (onboardingActiveElsewhere()) {
          setOnboardingConflict(true);
        }
      } catch {
        setVerified(false);
      } finally {
        setChecking(false);
      }
    };

    check();
    // `accessToken` fica de fora das dependências de propósito: o `decidedRef`
    // já garante uma decisão só, e tê-lo aqui põe o efeito a correr outra vez
    // a cada renovação de token.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [authLoading, refreshAccessToken]);

  // O aviso de conflito tem de ter saída. A marca do outro separador caduca
  // sozinha ao fim de STALE_MS sem batimento — separador fechado, browser
  // estaladelado —, mas a verificação do `check` acima é um retrato único,
  // feito ao montar. Sem isto, quem cai no aviso fica lá até recarregar à mão,
  // mesmo depois de o outro separador ter desaparecido.
  useEffect(() => {
    if (!onboardingConflict) return;
    const timer = setInterval(() => {
      if (!onboardingActiveElsewhere()) setOnboardingConflict(false);
    }, CONFLICT_RECHECK_MS);
    return () => clearInterval(timer);
  }, [onboardingConflict]);

  if (authLoading || checking) return <RouteLoader />;

  // A configuração já está feita: sai daqui sem montar o OnboardingProvider.
  if (alreadyCompleted) return <Navigate to="/dashboard/lessons" replace />;

  // Conflito de sessão — onboarding já activo noutro tab
  if (onboardingConflict) {
    // Mesmo fundo da página de autenticação (AuthHome): estes ecrãs
    // substituem-na e apareciam sobre preto.
    return (
      <div className="authhome-bg">
        <div className="authhome-mesh" />
        <div className="auth-panel text-center space-y-6">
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

  // 2FA pedida no registo: activa-se aqui, antes de começar o onboarding.
  if (verified && twoFactorPending) {
    return <TwoFactorSetupStep onDone={() => setTwoFactorPending(false)} />;
  }

  if (!verified) {
    // Mesmo fundo da página de autenticação (AuthHome): estes ecrãs
    // substituem-na e apareciam sobre preto.
    return (
      <div className="authhome-bg">
        <div className="authhome-mesh" />
        <div className="auth-panel text-center">
          <div className="text-5xl mb-8">✉️</div>
          <h1 className="auth-title">
            {t("verifyEmail")}
          </h1>
          <p className="auth-microcopy mb-10">
            {t("verifyEmailBody")}
          </p>
          <button
            onClick={() => navigate("/register?resend=1")}
            className="w-full bg-indigo-700 hover:bg-indigo-800 text-white font-black py-5 rounded-2xl text-xs uppercase tracking-widest transition-all active:scale-95"
          >
            {t("resendVerification")}
          </button>
        </div>
      </div>
    );
  }

  return (
    <OnboardingProvider>
      <OnboardingInner />
    </OnboardingProvider>
  );
};

/* ─── MOLDURA EXTERIOR ──────────────────────────────────────────────────────── */

/** A porta de fora: sem sessão iniciada manda para o login, com sessão entrega ao portão. */
const OnboardingLayout: React.FC = () => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) return <RouteLoader />;
  if (!isAuthenticated) return <Navigate to="/login" replace />;

  return <OnboardingGate />;
};

export default OnboardingLayout;
