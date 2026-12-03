// src/pages/auth/AuthHome.tsx
//
// Página inicial de autenticação, usada nas rotas "/", /login, /register,
// /password-reset/:token e /email-verify/:token. Lado esquerdo: logótipo,
// citação e três destaques, iguais nos dois modos. Lado direito: selector de
// língua, alternância entre entrar e criar conta, e o formulário do modo activo.
// O passo de 2FA substitui o formulário. A recuperação de password, a
// verificação de email e o reenvio da verificação abrem em modais por cima.
import { useEffect, useState } from "react";
import { useNavigate, useLocation, useParams, useSearchParams } from "react-router-dom";
import { ArrowLeft, BookOpen, MessageCircle, Flame } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { beginLoginTransition, endLoginTransition } from "../../lib/loginTransition";
import logo from "../../assets/logo.png";
import { useAuth } from "@/hooks/auth/useAuth";
import { useTranslation } from "../../hooks/i18n/useTranslation";
import { setOnboardingLanguage } from "../../i18n/language";
import { AlertModal } from "../../components/common/AlertModal";
import { leaveToLogin, listenToAuthChanges } from "../../lib/tabSync";
import { Modal, MODAL_LOADING_DURATION } from "../../components/common/Modal";
import { LoginFields } from "./LoginFields";
import { RegisterForm } from "./RegisterForm";
import { PasswordRecoveryModal } from "./PasswordRecoveryModal";
import { ResendVerificationModal } from "./ResendVerificationModal";
import { EmailVerifyModal } from "./EmailVerifyModal";
import { LanguageSelector } from "./LanguageSelector";
import { getInitialAuthLanguage } from "./authLanguageStorage";
import { setProfileLanguage, type RawLanguageChoice } from "../../i18n/language";
import { AuthRequestError } from "../../lib/authRequestError";
import { apiErrorKey } from "../../lib/apiErrors";
import { writeOnboardingCompleted } from "../../lib/onboardingCache";
import { AuthErrorBox } from "../../components/auth/AuthErrorBox";

/** Formulário visível no cartão: entrar ou criar conta. */
type AuthMode = "login" | "register";

/**
 * Desenha a moldura de ecrã dividido, o alternador Entrar/Criar conta, o passo
 * de verificação em dois passos e os modais que a rota pedir.
 */
const AuthHome: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { token: routeToken } = useParams<{ token?: string }>();
  const [searchParams] = useSearchParams();
  const { completeTwoFactorLogin } = useAuth();
  const { t } = useTranslation();

  /** Formulário visível; a rota /register começa em "register". */
  const [mode, setMode] = useState<AuthMode>(
    location.pathname === "/register" ? "register" : "login",
  );

  /** Língua escolhida no selector do topo, para esta página. */
  const [displayLang, setDisplayLang] = useState<RawLanguageChoice>(getInitialAuthLanguage);

  // true enquanto o modal de login bem-sucedido está visível, antes de navegar.
  const [showLoginSuccess, setShowLoginSuccess] = useState(false);

  // Propaga a escolha guardada (localStorage, de uma visita anterior a
  // esta página) para o sistema de i18n assim que este componente monta.
  useEffect(() => {
    if (displayLang !== "en") {
      setProfileLanguage(displayLang);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- correr só uma vez ao montar, displayLang aqui é o valor inicial lido do localStorage
  }, []);

  const handleLanguageChange = (lang: RawLanguageChoice) => {
    setDisplayLang(lang);
    setProfileLanguage(lang);
  };

  // Passo de 2FA depois de uma password correcta numa conta com 2FA.
  const [twoFactorToken, setTwoFactorToken] = useState<string | null>(null);

  // Outro separador terminou o registo, saiu para o login ou fez logout: este
  // recarrega, para não ficar com um formulário meio preenchido de uma conta
  // já terminada (lib/tabSync.ts).
  useEffect(() => listenToAuthChanges(() => window.location.replace("/login")), []);
  const [twoFactorCode, setTwoFactorCode] = useState("");
  const [twoFactorError, setTwoFactorError] = useState<string | null>(null);
  const [isVerifyingTwoFactor, setIsVerifyingTwoFactor] = useState(false);

  // Modal de recuperação de password: aberto pelo link "esqueci-me da password"
  // (passo de pedido) ou pela rota /password-reset/:token (passo de
  // confirmação).
  const [showPasswordRecovery, setShowPasswordRecovery] = useState(false);
  const isPasswordResetRoute = location.pathname.startsWith("/password-reset/");
  const isEmailVerifyRoute = location.pathname.startsWith("/email-verify/");

  // Depois de entrar, a navegação vai sempre para /dashboard/lessons (ou para o
  // onboarding), sem voltar à página anterior.

  // Esta página nunca faz parte do onboarding: limpa a língua do onboarding para
  // o selector de língua funcionar.
  useEffect(() => {
    setOnboardingLanguage(null);
  }, []);

  /** Troca de formulário e escreve a rota correspondente, sem nova entrada no histórico. */
  const switchMode = (next: AuthMode) => {
    setMode(next);
    navigate(`/${next}`, { replace: true, state: location.state });
  };

  // Enquanto esta página estiver montada depois de um login, é ela que navega
  // (lib/loginTransition.ts). A marca é levantada quando a página sai do ecrã,
  // que é exactamente quando a navegação terminou.
  useEffect(() => endLoginTransition, []);

  /* ── Depois de qualquer login bem sucedido (normal ou via 2FA) ──────────── */
  /**
   * Mostra o modal de login bem-sucedido durante MODAL_LOADING_DURATION e só
   * depois decide o destino: o onboarding se ainda faltar, senão o roadmap.
   *
   * @param token Access token devolvido pelo login.
   */
  const afterSuccessfulLogin = async (token: string) => {
    // Trava o redireccionamento automático do PublicRoute antes de o modal
    // aparecer: senão a guarda navegava primeiro e o modal piscava.
    beginLoginTransition();
    setShowLoginSuccess(true);
    await new Promise((resolve) => setTimeout(resolve, MODAL_LOADING_DURATION));
    try {
      const res = await apiFetch("/api/auth/me/", { token });
      if (res.ok) {
        const data = await res.json();
        const completed = data.onboarding_completed === true;
        // É o mesmo campo que o ProtectedRoute lê para decidir se deixa
        // passar (lib/onboardingCache.ts); guardá-lo aqui poupa-lhe o pedido,
        // que ele faria com o ecrã por desenhar.
        writeOnboardingCompleted(completed);
        if (!completed) {
          navigate("/onboarding", { replace: true });
        } else {
          navigate("/dashboard/lessons", { replace: true });
        }
        return;
      }
    } catch {
      // silent
    }
    navigate("/dashboard/lessons", { replace: true });
  };

  const handleTwoFactorSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!twoFactorToken || !twoFactorCode.trim()) return;
    setTwoFactorError(null);
    setIsVerifyingTwoFactor(true);
    try {
      const token = await completeTwoFactorLogin(twoFactorToken, twoFactorCode.trim());
      await afterSuccessfulLogin(token);
    } catch (err) {
      setTwoFactorError(
        t(err instanceof AuthRequestError ? apiErrorKey(err.code, "invalidCode") : "networkError"),
      );
    } finally {
      setIsVerifyingTwoFactor(false);
    }
  };

  // /register?resend=1 e /register?registered=1 abrem um AlertModal por cima do
  // cartão, que continua visível por baixo.
  const isResend = searchParams.get("resend") === "1";
  const isRegistered = searchParams.get("registered") === "1";

  return (
    <div className="authhome-bg">
      <div className="authhome-mesh" />

      <div className="authhome-shell">
        {/* ─── Marca — fixa, não troca com o toggle ────────────────────── */}
        {/* Numa coluna só (abaixo de xl) a marca fica acima do cartão e os
            argumentos abaixo dele, pela ordem do grid: o formulário fica
            antes dos argumentos. A partir de xl ficam os dois na coluna da
            esquerda, um por linha. */}
        <div className="authhome-hero-brand">
          {/* O logótipo leva à rota de raiz: de /register, de /pass-recovery
              ou do passo de verificação em dois passos volta-se ao princípio
              por ele. `replace` para não deixar o percurso no histórico. */}
          <button
            type="button"
            onClick={() => navigate("/", { replace: true })}
            aria-label={t("goToStart")}
            className="min-h-11 min-w-11 self-center xl:self-start xl:mb-auto rounded-xl"
          >
            <img src={logo} alt="AngloBot" className="authhome-hero-logo" />
          </button>

          <blockquote className="authhome-hero-quote">
            {t("authHeroQuote")}
          </blockquote>
        </div>

        <div className="authhome-hero-features">
            <div className="authhome-hero-feature">
              <span className="authhome-hero-feature-icon">
                <BookOpen size={18} />
              </span>
              <div>
                <p className="text-white font-bold text-sm">{t("authHeroFeature1Title")}</p>
                <p className="authhome-hero-feature-text">{t("authHeroFeature1Body")}</p>
              </div>
            </div>
            <div className="authhome-hero-feature">
              <span className="authhome-hero-feature-icon">
                <MessageCircle size={18} />
              </span>
              <div>
                <p className="text-white font-bold text-sm">{t("authHeroFeature2Title")}</p>
                <p className="authhome-hero-feature-text">{t("authHeroFeature2Body")}</p>
              </div>
            </div>
            <div className="authhome-hero-feature">
              <span className="authhome-hero-feature-icon">
                <Flame size={18} />
              </span>
              <div>
                <p className="text-white font-bold text-sm">{t("authHeroFeature3Title")}</p>
                <p className="authhome-hero-feature-text">{t("authHeroFeature3Body")}</p>
              </div>
            </div>
        </div>

        {/* ─── Cartão — 2FA, sub-ecrãs, ou o toggle Login/Registo ──────── */}
        {/* É o <main> da página: o *Saltar para o conteúdo* leva o foco aqui. */}
        <main id="conteudo" className="authhome-card">
          <div className="w-full max-w-md mx-auto">
            <div className="authhome-lang-selector-row">
              <LanguageSelector value={displayLang} onChange={handleLanguageChange} />
            </div>
            {twoFactorToken ? (
              <>
                <button
                  type="button"
                  onClick={() => {
                    setTwoFactorToken(null);
                    setTwoFactorCode("");
                    setTwoFactorError(null);
                  }}
                  aria-label={t("goBack")}
                  className="min-h-11 min-w-11 auth-back-btn"
                >
                  <ArrowLeft size={24} aria-hidden="true" />
                </button>

                <header className="text-center mb-12">
                  <h1 className="auth-title-sm">{t("twoFactorTitle")}</h1>
                  <p className="auth-note-text">{t("twoFactorBody")}</p>
                </header>

                <AuthErrorBox message={twoFactorError} />

                <form onSubmit={handleTwoFactorSubmit} className="space-y-5" noValidate>
                  {/* Sem placeholder: um "123456" a cinzento no meio do campo
                      lê-se como um código já escrito. O que o campo espera
                      está no texto acima e na contagem abaixo. */}
                  {/* Sem `inputMode="numeric"`: é o mesmo campo do código de
                      recuperação, que leva letras e hífen. Com o teclado
                      numérico, num telemóvel não há como o escrever. */}
                  <input
                    type="text"
                    autoComplete="one-time-code"
                    maxLength={40}
                    value={twoFactorCode}
                    onChange={(e) => setTwoFactorCode(e.target.value.replace(/[^0-9A-Za-z-]/g, ""))}
                    aria-label={t("twoFactorTitle")}
                    aria-describedby="two-factor-code-help"
                    autoFocus
                    className="w-full text-center tracking-[0.4em] text-2xl px-6 py-5 rounded-2xl border border-white/40 bg-white/5 text-white outline-none transition-all focus:bg-white/10 focus:border-white/40 shadow-inner"
                  />
                  <div id="two-factor-code-help" className="space-y-1 text-center">
                    {/* Contagem enquanto escreve; o aviso do código de
                        recuperação só depois de o campo ficar vazio outra vez
                        ou de o código falhar, para não competir com ele. */}
                    {twoFactorCode.length > 0 && twoFactorCode.length < 6 && (
                      <p className="text-xs text-white/80" aria-live="polite">
                        {t("twoFactorCodeProgress").replace("{count}", String(twoFactorCode.length))}
                      </p>
                    )}
                    {(twoFactorCode.length === 0 || twoFactorError) && (
                      <p className="text-xs text-white/80">{t("twoFactorBackupHint")}</p>
                    )}
                  </div>

                  <button
                    type="submit"
                    disabled={isVerifyingTwoFactor || !twoFactorCode.trim()}
                    className="min-h-11 min-w-11 auth-btn-white transition-all active:scale-95 hover:bg-indigo-50 shadow-xl shadow-white/5 disabled:opacity-50 mt-4"
                  >
                    {isVerifyingTwoFactor ? t("connecting") : t("verifyCode")}
                  </button>
                </form>
              </>
            ) : (
              <>
                <div role="tablist" aria-label={t("loginButton") + " / " + t("createAccount")} className="authhome-toggle">
                  <button
                    type="button"
                    role="tab"
                    aria-selected={mode === "login"}
                    onClick={() => switchMode("login")}
                    className={`min-h-11 min-w-11 authhome-toggle-btn ${mode === "login" ? "authhome-toggle-btn-active" : "authhome-toggle-btn-inactive"}`}
                  >
                    {t("logIn")}
                  </button>
                  <button
                    type="button"
                    role="tab"
                    aria-selected={mode === "register"}
                    onClick={() => switchMode("register")}
                    className={`min-h-11 min-w-11 authhome-toggle-btn ${mode === "register" ? "authhome-toggle-btn-active" : "authhome-toggle-btn-inactive"}`}
                  >
                    {t("createAccount")}
                  </button>
                </div>

                {mode === "login" ? (
                  <LoginFields
                    onForgotPassword={() => setShowPasswordRecovery(true)}
                    onTwoFactorRequired={setTwoFactorToken}
                    onLoginSuccess={afterSuccessfulLogin}
                  />
                ) : (
                  <RegisterForm />
                )}
              </>
            )}
          </div>
        </main>
      </div>

      {/* ─── Modais desta página: login bem-sucedido, recuperação de
          password, reenvio da verificação, registo concluído e verificação
          de email. ─── */}

      {/* Modal de login bem-sucedido. */}
      <Modal
        isOpen={showLoginSuccess}
        loading
        loadingTitle={t("loginSuccessTitle")}
        loadingSubtitle={t("loginSuccessSubtitle")}
      >
        <></>
      </Modal>

      <PasswordRecoveryModal
        isOpen={showPasswordRecovery || isPasswordResetRoute}
        token={isPasswordResetRoute ? routeToken : null}
        onClose={() => {
          setShowPasswordRecovery(false);
          if (isPasswordResetRoute) navigate("/login", { replace: true });
        }}
      />

      <ResendVerificationModal
        isOpen={isResend}
        onClose={() => leaveToLogin()}
      />

      <AlertModal
        isOpen={isRegistered}
        onClose={() => leaveToLogin("registered")}
        variant="success"
        title={t("checkYourInbox")}
        body={t("checkInboxRegisterBody")}
        cta={{ label: t("backToLogin"), onClick: () => leaveToLogin("registered") }}
      />

      {isEmailVerifyRoute && routeToken && (
        <EmailVerifyModal
          isOpen
          token={routeToken}
          onClose={() => leaveToLogin()}
          onGoToLogin={() => leaveToLogin()}
          onGoToRegisterResend={() => navigate("/register?resend=1", { replace: true })}
          onContinueAuthenticated={() => navigate("/onboarding", { replace: true })}
        />
      )}
    </div>
  );
};

export default AuthHome;
